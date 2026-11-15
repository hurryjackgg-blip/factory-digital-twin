-- 注意：行顺序即 id 顺序，而前端"生产工序联动"按 id 顺序展示，
-- 因此这里的顺序必须与 catalog/device-catalog.json 的 devices 数组（工艺顺序）保持一致。
INSERT INTO device (device_code, device_name, device_type, line_code, status, model_node)
VALUES
 ('FEEDER_001', '压印上料机', 'FEEDER', 'LINE_001', 'RUNNING', 'FEEDER_001'),
 ('CONVEYOR_001', '压印输送机', 'CONVEYOR', 'LINE_001', 'RUNNING', 'CONVEYOR_001'),
 ('MOTOR_001', '压印驱动电机', 'MOTOR', 'LINE_001', 'RUNNING', 'MOTOR_001'),
 ('VISION_001', '压印质检机', 'VISION', 'LINE_001', 'RUNNING', 'VISION_001'),
 ('ROBOT_001', '压印成型单元', 'ROBOT', 'LINE_001', 'RUNNING', 'ROBOT_001'),
 ('PACKER_001', '压印收料机', 'PACKER', 'LINE_001', 'RUNNING', 'PACKER_001'),
 ('FEEDER_002', '分拣上料机', 'FEEDER', 'LINE_002', 'RUNNING', 'FEEDER_002'),
 ('CONVEYOR_002', '分拣输送机', 'CONVEYOR', 'LINE_002', 'RUNNING', 'CONVEYOR_002'),
 ('MOTOR_002', '分拣驱动电机', 'MOTOR', 'LINE_002', 'RUNNING', 'MOTOR_002'),
 ('WEIGH_002', '成品称重机', 'WEIGH', 'LINE_002', 'RUNNING', 'WEIGH_002'),
 ('SORTER_002', '自动分拣机', 'SORTER', 'LINE_002', 'RUNNING', 'SORTER_002'),
 ('PACKER_002', '分拣包装机', 'PACKER', 'LINE_002', 'RUNNING', 'PACKER_002')
ON DUPLICATE KEY UPDATE device_name = VALUES(device_name);
