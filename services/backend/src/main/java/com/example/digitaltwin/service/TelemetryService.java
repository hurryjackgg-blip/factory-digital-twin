package com.example.digitaltwin.service;

import com.example.digitaltwin.model.TelemetryMessage;
import com.example.digitaltwin.repository.AlarmRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.messaging.simp.SimpMessagingTemplate;
import org.springframework.stereotype.Service;
import java.util.Set;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

@Service
@RequiredArgsConstructor
public class TelemetryService {
    private final ObjectMapper objectMapper;
    private final JdbcTemplate jdbcTemplate;
    private final SimpMessagingTemplate messagingTemplate;
    private final AlarmRepository alarmRepository;
    private final Set<String> activeConditions = ConcurrentHashMap.newKeySet();

    public void handle(TelemetryMessage message) {
        try {
            String lineCode = message.lineCode() == null ? "LINE_001" : message.lineCode();
            String deviceName = message.deviceName() == null ? message.deviceCode() : message.deviceName();
            jdbcTemplate.update("INSERT INTO device(device_code,device_name,device_type,line_code,status,model_node) VALUES (?,?,?,?,?,?) "
                    + "ON DUPLICATE KEY UPDATE device_name=VALUES(device_name), device_type=VALUES(device_type), "
                    + "line_code=VALUES(line_code), status=VALUES(status), updated_at=CURRENT_TIMESTAMP",
                message.deviceCode(), deviceName, message.deviceType(), lineCode, message.status(), message.deviceCode());
            String payload = objectMapper.writeValueAsString(message.metrics());
            jdbcTemplate.update("INSERT INTO device_telemetry(device_code,status,payload,collected_at) VALUES (?,?,?,?)",
                message.deviceCode(), message.status(), payload, java.sql.Timestamp.from(message.timestamp()));
        } catch (Exception ignored) { /* 数据库不可用时仍允许实时链路运行 */ }
        createAlarms(message);
        messagingTemplate.convertAndSend("/topic/telemetry", message);
    }

    private void createAlarms(TelemetryMessage message) {
        try {
            if ("SAFETY_PLC".equals(message.deviceType())) {
                createSafetyAlarm(message);
                return;
            }
            Object temperature = message.metrics().get("temperature");
            String temperatureKey = message.deviceCode() + ":HIGH_TEMPERATURE";
            if (temperature instanceof Number number && number.doubleValue() >= 75) {
                String title = "电机温度过高";
                if (activeConditions.add(temperatureKey) && !alarmRepository.hasOpen(message.deviceCode(), title)) {
                    alarmRepository.create(message.deviceCode(), "HIGH", title,
                        "当前温度 " + number.doubleValue() + "℃，已超过 75℃阈值");
                }
            } else activeConditions.remove(temperatureKey);

            String faultKey = message.deviceCode() + ":FAULT";
            if ("FAULT".equals(message.status()) && !isSafetyDevice(message.deviceType())) {
                String title = "设备故障";
                if (activeConditions.add(faultKey) && !alarmRepository.hasOpen(message.deviceCode(), title)) {
                    alarmRepository.create(message.deviceCode(), "CRITICAL", title, "设备上报 FAULT 状态");
                }
            } else activeConditions.remove(faultKey);
        } catch (Exception ignored) { }
    }

    private void createSafetyAlarm(TelemetryMessage message) {
        String event = String.valueOf(message.metrics().getOrDefault("safetyEvent", "NONE"));
        if ("NONE".equals(event)) return;
        Map<String, String[]> descriptions = Map.of(
            "FOREIGN_OBJECT", new String[]{"HIGH", "异物侵入联锁", "异物可能导致卡料堵转，已停止流水线"},
            "HUMAN_INTRUSION", new String[]{"CRITICAL", "人员侵入危险区", "安全光栅被遮挡，已执行人身安全急停"},
            "FIRE", new String[]{"CRITICAL", "火灾联锁启动", "已报警、停机、切断主电源并启动消防排风和喷淋"},
            "POWER_LOSS", new String[]{"HIGH", "市电失电", "已保存设备状态并切换 UPS，禁止恢复供电后自动启动"},
            "VOLTAGE_SAG", new String[]{"HIGH", "电压骤降", "已进入掉电保护并保存运行状态，等待人工复位"},
            "LEAKAGE", new String[]{"CRITICAL", "漏电保护动作", "检测到外壳漏电或接地故障，已跳闸并切断动力电源"}
        );
        String[] alarm = descriptions.get(event);
        if (alarm == null) return;
        String key = message.lineCode() + ":SAFETY:" + event;
        if (activeConditions.add(key) && !alarmRepository.hasOpen(message.deviceCode(), alarm[1])) {
            alarmRepository.create(message.deviceCode(), alarm[0], alarm[1], alarm[2]);
        }
    }

    private boolean isSafetyDevice(String type) {
        return Set.of("PHOTOELECTRIC", "PRESSURE", "METAL_DETECTOR", "LIGHT_CURTAIN", "SMOKE", "HEAT",
            "GAS", "POWER_MONITOR", "LEAKAGE", "SAFETY_PLC").contains(type);
    }
}
