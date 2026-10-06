package com.example.digitaltwin.controller;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Base64;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

@RestController
@RequestMapping("/api/auth")
public class AuthController {
    @Value("${app.auth.username:admin}") private String configuredUsername;
    @Value("${app.auth.password:admin123}") private String configuredPassword;
    private final Map<String, String> changedPasswords = new ConcurrentHashMap<>();

    @PostMapping("/login")
    public ResponseEntity<Map<String, String>> login(@RequestBody LoginRequest request) {
        Account account = resolve(request.username(), request.password());
        if (account == null) {
            return ResponseEntity.status(401).build();
        }
        String payload = request.username() + ":" + account.role() + ":" + Instant.now().plusSeconds(8 * 60 * 60).getEpochSecond();
        String token = Base64.getUrlEncoder().withoutPadding().encodeToString(payload.getBytes(StandardCharsets.UTF_8));
        return ResponseEntity.ok(Map.of("token", token, "displayName", account.displayName(), "role", account.role()));
    }

    private Account resolve(String username, String password) {
        if (configuredUsername.equals(username) && passwordMatches(username, password, configuredPassword)) return new Account("系统管理员", "ADMIN");
        if ("maintainer".equals(username) && passwordMatches(username, password, "maint123")) return new Account("维护工程师", "MAINTAINER");
        if ("operator".equals(username) && passwordMatches(username, password, "operator123")) return new Account("生产操作员", "OPERATOR");
        return null;
    }

    @PostMapping("/change-password")
    public ResponseEntity<Map<String, String>> changePassword(@RequestBody ChangePasswordRequest request) {
        if (request.username() == null || resolve(request.username(), request.currentPassword()) == null) {
            return ResponseEntity.status(401).body(Map.of("message", "当前密码不正确"));
        }
        if (request.newPassword() == null || request.newPassword().length() < 6) {
            return ResponseEntity.badRequest().body(Map.of("message", "新密码至少需要 6 位"));
        }
        changedPasswords.put(request.username(), request.newPassword());
        return ResponseEntity.ok(Map.of("message", "密码已更新，请重新登录"));
    }

    private boolean passwordMatches(String username, String supplied, String defaultPassword) {
        return changedPasswords.getOrDefault(username, defaultPassword).equals(supplied);
    }

    public record LoginRequest(String username, String password) {}
    public record ChangePasswordRequest(String username, String currentPassword, String newPassword) {}
    private record Account(String displayName, String role) {}
}
