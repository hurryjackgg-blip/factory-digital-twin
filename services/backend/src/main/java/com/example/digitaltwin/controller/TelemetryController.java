package com.example.digitaltwin.controller;

import com.example.digitaltwin.model.TelemetryHistory;
import com.example.digitaltwin.repository.TelemetryRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.*;
import java.util.List;

@RestController
@RequestMapping("/api/telemetry")
@RequiredArgsConstructor
public class TelemetryController {
    private final TelemetryRepository repository;
    @GetMapping("/{deviceCode}")
    public List<TelemetryHistory> recent(@PathVariable String deviceCode,
                                         @RequestParam(defaultValue = "50") int limit) {
        return repository.findRecent(deviceCode, limit);
    }
}
