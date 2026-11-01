package com.example.digitaltwin.model;

import com.fasterxml.jackson.annotation.JsonInclude;

@JsonInclude(JsonInclude.Include.NON_NULL)
public record DeviceCommand(String command, Long durationMs) {
    public DeviceCommand(String command) {
        this(command, null);
    }
}
