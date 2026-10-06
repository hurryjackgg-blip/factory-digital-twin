package com.example.digitaltwin.model;

import java.time.Instant;
import java.util.Map;

public record TelemetryMessage(String deviceCode, String deviceName, String deviceType, String lineCode, String status,
                               Map<String, Object> metrics, Instant timestamp) {}
