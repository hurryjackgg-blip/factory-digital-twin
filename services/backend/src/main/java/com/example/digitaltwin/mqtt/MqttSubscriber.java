package com.example.digitaltwin.mqtt;

import com.example.digitaltwin.model.TelemetryMessage;
import com.example.digitaltwin.service.TelemetryService;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.eclipse.paho.client.mqttv3.*;
import org.eclipse.paho.client.mqttv3.persist.MemoryPersistence;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

@Component
@RequiredArgsConstructor
@Slf4j
public class MqttSubscriber {
    private final ObjectMapper objectMapper;
    private final TelemetryService telemetryService;
    @Value("${app.mqtt.broker}") private String broker;
    @Value("${app.mqtt.client-id}") private String clientId;
    @Value("${app.mqtt.telemetry-topic}") private String telemetryTopic;
    private MqttClient client;
    private final ScheduledExecutorService retryExecutor = Executors.newSingleThreadScheduledExecutor();

    public MqttClient getClient() { return client; }

    @PostConstruct
    public synchronized void connect() {
        try {
            if (client != null && client.isConnected()) return;
            if (client == null) client = new MqttClient(broker, clientId, new MemoryPersistence());
            MqttConnectOptions options = new MqttConnectOptions();
            options.setAutomaticReconnect(true); options.setCleanSession(true);
            client.connect(options);
            client.subscribe(telemetryTopic, (topic, message) -> {
                try { telemetryService.handle(objectMapper.readValue(message.getPayload(), TelemetryMessage.class)); }
                catch (Exception ex) { log.warn("Invalid telemetry on topic {}", topic, ex); }
            });
            log.info("MQTT connected to {} and subscribed to {}", broker, telemetryTopic);
        } catch (MqttException ex) {
            log.warn("MQTT connection to {} failed; retrying in 5 seconds: {}", broker, ex.getMessage());
            retryExecutor.schedule(this::connect, 5, TimeUnit.SECONDS);
        }
    }

    @PreDestroy
    public void close() {
        retryExecutor.shutdownNow();
        try { if (client != null && client.isConnected()) client.disconnect(); } catch (MqttException ignored) { }
    }
}
