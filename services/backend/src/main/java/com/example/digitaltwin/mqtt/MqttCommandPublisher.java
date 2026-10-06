package com.example.digitaltwin.mqtt;

import com.example.digitaltwin.model.DeviceCommand;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import org.eclipse.paho.client.mqttv3.MqttClient;
import org.eclipse.paho.client.mqttv3.MqttMessage;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

@Component
@RequiredArgsConstructor
public class MqttCommandPublisher {
    private final ObjectMapper objectMapper;
    private final MqttSubscriber subscriber;
    @Value("${app.mqtt.command-topic-prefix:factory}") private String topicPrefix;

    public void publish(String lineCode, String deviceCode, DeviceCommand command) {
        try {
            MqttClient client = subscriber.getClient();
            if (client == null || !client.isConnected()) throw new IllegalStateException("MQTT broker is not connected");
            MqttMessage message = new MqttMessage(objectMapper.writeValueAsBytes(command));
            message.setQos(1);
            client.publish(String.format("%s/%s/%s/command", topicPrefix, lineCode, deviceCode), message);
        } catch (Exception ex) { throw new IllegalStateException("Failed to publish device command", ex); }
    }
}
