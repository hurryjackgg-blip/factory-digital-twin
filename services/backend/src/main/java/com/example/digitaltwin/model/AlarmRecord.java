package com.example.digitaltwin.model;

import java.time.LocalDateTime;

public record AlarmRecord(Long id, String deviceCode, String level, String title,
                          String message, String status, LocalDateTime createdAt,
                          LocalDateTime resolvedAt) {}
