package com.example.digitaltwin.model;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

import java.time.Instant;

/**
 * 设备指令回执。
 *
 * <p>由设备模拟器发布到 {@code factory/{lineCode}/{deviceCode}/command-ack}，后端订阅后
 * 转发到 WebSocket {@code /topic/command-ack}，前端据此提示"指令已执行"或"被拒绝及原因"。
 */
@JsonIgnoreProperties(ignoreUnknown = true)
public record CommandAck(String lineCode, String deviceCode, String command, boolean accepted,
                         String code, String reason, String mode, Instant timestamp) {
}
