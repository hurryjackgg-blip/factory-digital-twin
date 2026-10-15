package com.example.digitaltwin.service;

import com.example.digitaltwin.model.CommandAck;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.messaging.simp.SimpMessagingTemplate;
import org.springframework.stereotype.Service;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * 指令回执转发：设备侧的执行结果通过它推送到前端，并保留每条产线最近一次结果供查询。
 *
 * <p>保留最近一次结果是为了页面刷新后仍能回答"刚才那条指令到底执行了没有"。
 */
@Service
@RequiredArgsConstructor
@Slf4j
public class CommandAckService {
    private final SimpMessagingTemplate messagingTemplate;
    private final Map<String, CommandAck> latestByLine = new ConcurrentHashMap<>();

    public void handle(CommandAck ack) {
        if (ack == null || ack.lineCode() == null) return;
        latestByLine.put(ack.lineCode(), ack);
        messagingTemplate.convertAndSend("/topic/command-ack", ack);
        if (ack.accepted()) {
            log.info("指令回执 {}/{} {} 已接受（{}）", ack.lineCode(), ack.deviceCode(), ack.command(), ack.code());
        } else {
            log.warn("指令回执 {}/{} {} 被拒绝（{}）：{}", ack.lineCode(), ack.deviceCode(), ack.command(),
                ack.code(), ack.reason());
        }
    }

    public CommandAck latest(String lineCode) {
        return latestByLine.get(lineCode);
    }
}
