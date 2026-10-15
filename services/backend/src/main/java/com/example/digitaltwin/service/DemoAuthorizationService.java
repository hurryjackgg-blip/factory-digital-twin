package com.example.digitaltwin.service;

import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;
import java.nio.charset.StandardCharsets;
import java.util.Base64;
import java.util.Set;

@Service
public class DemoAuthorizationService {
    private static final Set<String> OPERATOR_COMMANDS = Set.of("START", "STOP", "MODE_AUTO", "MODE_MANUAL", "JOG");
    private static final Set<String> MAINTAINER_COMMANDS = Set.of(
        "START", "STOP", "RESET", "RESET_ALL", "CLEAR_FAULT", "SAFETY_RESET", "MODE_AUTO", "MODE_MANUAL",
        "MODE_MAINTENANCE", "JOG", "FAULT", "INJECT_FAULT", "OVERHEAT", "COOL_DOWN",
        "FOREIGN_OBJECT", "HUMAN_INTRUSION", "FIRE", "POWER_LOSS", "VOLTAGE_SAG", "LEAKAGE");

    public String role(String authorization) {
        try {
            if (authorization == null || !authorization.startsWith("Bearer ")) return "ANONYMOUS";
            String payload = new String(Base64.getUrlDecoder().decode(authorization.substring(7)), StandardCharsets.UTF_8);
            String[] fields = payload.split(":");
            if (fields.length < 3 || Long.parseLong(fields[2]) < System.currentTimeMillis() / 1000) return "ANONYMOUS";
            return fields[1];
        } catch (Exception ignored) { return "ANONYMOUS"; }
    }

    public void requireCommand(String authorization, String command) {
        String role = role(authorization);
        if ("ANONYMOUS".equals(role)) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "登录已过期，请重新登录");
        }
        String normalized = command == null ? "" : command.toUpperCase();
        boolean allowed = "ADMIN".equals(role) || ("MAINTAINER".equals(role) && MAINTAINER_COMMANDS.contains(normalized))
            || ("OPERATOR".equals(role) && OPERATOR_COMMANDS.contains(normalized));
        if (!allowed) throw new ResponseStatusException(HttpStatus.FORBIDDEN, "当前角色无权执行该操作");
    }
}
