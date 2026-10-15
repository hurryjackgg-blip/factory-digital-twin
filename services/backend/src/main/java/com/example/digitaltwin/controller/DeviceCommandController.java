package com.example.digitaltwin.controller;

import com.example.digitaltwin.model.DeviceCommand;
import com.example.digitaltwin.model.CommandAck;
import com.example.digitaltwin.mqtt.MqttCommandPublisher;
import com.example.digitaltwin.service.CommandAckService;
import com.example.digitaltwin.service.DemoAuthorizationService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/devices")
@RequiredArgsConstructor
public class DeviceCommandController {
    private final MqttCommandPublisher publisher;
    private final DemoAuthorizationService authorizationService;
    private final CommandAckService commandAckService;

    @PostMapping("/{lineCode}/{deviceCode}/command")
    public ResponseEntity<Void> command(@PathVariable String lineCode, @PathVariable String deviceCode,
                                        @RequestBody DeviceCommand command,
                                        @RequestHeader(value = "Authorization", required = false) String authorization) {
        authorizationService.requireCommand(authorization, command.command());
        publisher.publish(lineCode, deviceCode, command);
        return ResponseEntity.accepted().build();
    }

    /** 最近一次指令回执。用于页面刷新后确认"指令到底执行了没有"。 */
    @GetMapping("/{lineCode}/command-ack")
    public ResponseEntity<CommandAck> latestAck(@PathVariable String lineCode) {
        CommandAck ack = commandAckService.latest(lineCode);
        return ack == null ? ResponseEntity.notFound().build() : ResponseEntity.ok(ack);
    }
}
