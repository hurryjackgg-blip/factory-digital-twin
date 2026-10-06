package com.example.digitaltwin.repository;

import com.example.digitaltwin.model.AlarmRecord;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import java.util.List;

@Repository
@RequiredArgsConstructor
public class AlarmRepository {
    private final JdbcTemplate jdbcTemplate;

    public List<AlarmRecord> findAll(String status) {
        String sql = "SELECT id, device_code, level, title, message, status, created_at, resolved_at "
            + "FROM alarm_record " + (status == null || status.isBlank() ? "" : "WHERE status=? ")
            + "ORDER BY created_at DESC LIMIT 200";
        if (status == null || status.isBlank()) return jdbcTemplate.query(sql, this::map);
        return jdbcTemplate.query(sql, this::map, status);
    }

    public int resolve(long id) {
        return jdbcTemplate.update("UPDATE alarm_record SET status='RESOLVED', resolved_at=CURRENT_TIMESTAMP WHERE id=?", id);
    }

    public boolean hasOpen(String deviceCode, String title) {
        Integer count = jdbcTemplate.queryForObject(
            "SELECT COUNT(*) FROM alarm_record WHERE device_code=? AND title=? AND status='OPEN'",
            Integer.class, deviceCode, title);
        return count != null && count > 0;
    }

    public void create(String deviceCode, String level, String title, String message) {
        jdbcTemplate.update("INSERT INTO alarm_record(device_code,level,title,message) VALUES (?,?,?,?)",
            deviceCode, level, title, message);
    }

    private AlarmRecord map(java.sql.ResultSet rs, int row) throws java.sql.SQLException {
        return new AlarmRecord(rs.getLong("id"), rs.getString("device_code"), rs.getString("level"),
            rs.getString("title"), rs.getString("message"), rs.getString("status"),
            rs.getTimestamp("created_at").toLocalDateTime(),
            rs.getTimestamp("resolved_at") == null ? null : rs.getTimestamp("resolved_at").toLocalDateTime());
    }
}
