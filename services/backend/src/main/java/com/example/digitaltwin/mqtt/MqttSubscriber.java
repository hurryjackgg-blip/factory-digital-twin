package com.example.digitaltwin.mqtt;

import com.example.digitaltwin.model.TelemetryMessage;
import com.example.digitaltwin.model.CommandAck;
import com.example.digitaltwin.service.CommandAckService;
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
    private final CommandAckService commandAckService;
    @Value("${app.mqtt.broker}") private String broker;
    @Value("${app.mqtt.client-id}") private String clientId;
    @Value("${app.mqtt.telemetry-topic}") private String telemetryTopic;
    @Value("${app.mqtt.command-ack-topic:factory/+/+/command-ack}") private String commandAckTopic;
    private MqttClient client;
    private final ScheduledExecutorService retryExecutor = Executors.newSingleThreadScheduledExecutor();

    public MqttClient getClient() { return client; }

    @PostConstruct
    public synchronized void connect() {
        try {
            if (client != null && client.isConnected()) return;
            if (client == null) {
                client = new MqttClient(broker, clientId, new MemoryPersistence());
                client.setCallback(new MqttCallbackExtended() {
                    @Override
                    public void connectComplete(boolean reconnect, String serverURI) {
                        subscribeTopics(reconnect);
                    }

                    @Override
                    public void connectionLost(Throwable cause) {
                        log.warn("MQTT connection lost; automatic reconnect is enabled: {}",
                            cause == null ? "unknown cause" : cause.getMessage());
                    }

                    @Override
                    public void messageArrived(String topic, MqttMessage message) {
                        try {
                            if (topic.endsWith("/command-ack")) {
                                commandAckService.handle(objectMapper.readValue(message.getPayload(), CommandAck.class));
                            } else {
                                telemetryService.handle(objectMapper.readValue(message.getPayload(), TelemetryMessage.class));
                            }
                        } catch (Exception ex) { log.warn("Invalid MQTT payload on topic {}", topic, ex); }
                    }

                    @Override
                    public void deliveryComplete(IMqttDeliveryToken token) { }
                });
            }
            MqttConnectOptions options = new MqttConnectOptions();
            options.setAutomaticReconnect(true); options.setCleanSession(true);
            client.connect(options);
        } catch (MqttException ex) {
            log.warn("MQTT connection to {} failed; retrying in 5 seconds: {}", broker, ex.getMessage());
            retryExecutor.schedule(this::connect, 5, TimeUnit.SECONDS);
        }
    }

    private synchronized void subscribeTopics(boolean reconnect) {
        try {
            if (client == null || !client.isConnected()) return;
            client.subscribe(telemetryTopic, 1);
            client.subscribe(commandAckTopic, 1);
            log.info("MQTT {} to {} and subscribed to {} and {}",
                reconnect ? "reconnected" : "connected", broker, telemetryTopic, commandAckTopic);
        } catch (MqttException ex) {
            log.warn("MQTT subscription to {} failed: {}", telemetryTopic, ex.getMessage());
        }
    }

    @PreDestroy
    public void close() {
        retryExecutor.shutdownNow();
        try { if (client != null && client.isConnected()) client.disconnect(); } catch (MqttException ignored) { }
    }
}
