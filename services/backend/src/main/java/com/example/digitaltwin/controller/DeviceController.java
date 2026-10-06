package com.example.digitaltwin.controller;

import com.example.digitaltwin.model.Device;
import com.example.digitaltwin.repository.DeviceRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import java.util.List;

@RestController
@RequestMapping("/api/devices")
@RequiredArgsConstructor
public class DeviceController {
    private final DeviceRepository repository;
    @GetMapping public List<Device> list() { return repository.findAll(); }
}
