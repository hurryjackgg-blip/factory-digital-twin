-- 注意：行顺序即 id 顺序，而前端"生产工序联动"按 id 顺序展示，
-- 因此这里的顺序必须与 catalog/device-catalog.json 的 devices 数组（工艺顺序）保持一致。
INSERT INTO device (device_code, device_name, device_type, line_code, status, model_node)
VALUES
 ('FEEDER_001', '自动上料机', 'FEEDER', 'LINE_001', 'RUNNING', 'FEEDER_001'),
 ('CONVEYOR_001', '主输送机', 'CONVEYOR', 'LINE_001', 'RUNNING', 'CONVEYOR_001'),
 ('MOTOR_001', '驱动电机', 'MOTOR', 'LINE_001', 'RUNNING', 'MOTOR_001'),
 ('VISION_001', '视觉检测机', 'VISION', 'LINE_001', 'RUNNING', 'VISION_001'),
 ('ROBOT_001', '六轴装配机器人', 'ROBOT', 'LINE_001', 'RUNNING', 'ROBOT_001'),
 ('PACKER_001', '自动封装机', 'PACKER', 'LINE_001', 'RUNNING', 'PACKER_001'),
 ('FEEDER_002', '自动上料机', 'FEEDER', 'LINE_002', 'RUNNING', 'FEEDER_002'),
 ('CONVEYOR_002', '主输送机', 'CONVEYOR', 'LINE_002', 'RUNNING', 'CONVEYOR_002'),
 ('MOTOR_002', '驱动电机', 'MOTOR', 'LINE_002', 'RUNNING', 'MOTOR_002'),
 ('WEIGH_002', '动态称重机', 'WEIGH', 'LINE_002', 'RUNNING', 'WEIGH_002'),
 ('SORTER_002', '伺服分拣机', 'SORTER', 'LINE_002', 'RUNNING', 'SORTER_002'),
 ('PACKER_002', '自动封装机', 'PACKER', 'LINE_002', 'RUNNING', 'PACKER_002'),
 ('FEEDER_003', '振动上料机', 'FEEDER', 'LINE_003', 'RUNNING', 'FEEDER_003'),
 ('CONVEYOR_003', '柔性输送机', 'CONVEYOR', 'LINE_003', 'RUNNING', 'CONVEYOR_003'),
 ('MOTOR_003', '伺服驱动电机', 'MOTOR', 'LINE_003', 'RUNNING', 'MOTOR_003'),
 ('VISION_003', '三维视觉检测机', 'VISION', 'LINE_003', 'RUNNING', 'VISION_003'),
 ('ROBOT_003', '柔性装配机器人', 'ROBOT', 'LINE_003', 'RUNNING', 'ROBOT_003'),
 ('PALLETIZER_003', '码垛工作站', 'PALLETIZER', 'LINE_003', 'RUNNING', 'PALLETIZER_003')
ON DUPLICATE KEY UPDATE device_name = VALUES(device_name);
