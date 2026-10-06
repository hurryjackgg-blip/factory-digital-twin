package com.example.digitaltwin.repository;

import com.example.digitaltwin.model.TelemetryHistory;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import java.time.LocalDateTime;
import java.util.List;

@Repository
@RequiredArgsConstructor
public class TelemetryRepository {
    private final JdbcTemplate jdbcTemplate;

    public List<TelemetryHistory> findRecent(String deviceCode, int limit) {
        int safeLimit = Math.min(Math.max(limit, 1), 500);
        String sql = "SELECT id, device_code, status, CAST(payload AS CHAR), collected_at "
            + "FROM device_telemetry WHERE device_code=? ORDER BY collected_at DESC LIMIT " + safeLimit;
        return jdbcTemplate.query(sql, (rs, row) -> new TelemetryHistory(
            rs.getLong("id"), rs.getString("device_code"), rs.getString("status"),
            rs.getString(4), rs.getTimestamp("collected_at").toLocalDateTime()), deviceCode);
    }
}
