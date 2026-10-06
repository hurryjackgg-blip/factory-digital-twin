package com.example.digitaltwin.model;

import java.time.LocalDateTime;

public record TelemetryHistory(Long id, String deviceCode, String status, String payload,
                               LocalDateTime collectedAt) {}
