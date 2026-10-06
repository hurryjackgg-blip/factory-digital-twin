package com.example.digitaltwin.model;

import lombok.Data;
import java.time.LocalDateTime;

@Data
public class Device {
    private Long id;
    private String deviceCode;
    private String deviceName;
    private String deviceType;
    private String lineCode;
    private String status;
    private String modelNode;
    private Boolean enabled;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;
}
