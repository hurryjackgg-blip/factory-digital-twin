package com.example.digitaltwin.controller;

import com.example.digitaltwin.model.AlarmRecord;
import com.example.digitaltwin.repository.AlarmRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.List;

@RestController
@RequestMapping("/api/alarms")
@RequiredArgsConstructor
public class AlarmController {
    private final AlarmRepository repository;
    @GetMapping public List<AlarmRecord> list(@RequestParam(required = false) String status) { return repository.findAll(status); }
    @PostMapping("/{id}/resolve") public ResponseEntity<Void> resolve(@PathVariable long id) {
        return repository.resolve(id) > 0 ? ResponseEntity.noContent().build() : ResponseEntity.notFound().build();
    }
}
