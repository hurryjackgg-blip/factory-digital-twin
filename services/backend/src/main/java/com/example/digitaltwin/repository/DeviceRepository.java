package com.example.digitaltwin.repository;

import com.example.digitaltwin.model.Device;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Select;
import java.util.List;

@Mapper
public interface DeviceRepository {
    @Select("SELECT id, device_code AS deviceCode, device_name AS deviceName, device_type AS deviceType, line_code AS lineCode, status, model_node AS modelNode, enabled, created_at AS createdAt, updated_at AS updatedAt FROM device ORDER BY id")
    List<Device> findAll();
}
