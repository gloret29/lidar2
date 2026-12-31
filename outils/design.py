"""Description unique de la carte : composants, liaisons et placement.

Repère de placement : origine au centre de la carte, x vers la droite,
y vers le haut (vue côté composants), en millimètres.
"""

PARTS = []


def P(ref, value, sym, fp, lcsc, x, y, rot, nets, bloc):
    PARTS.append(dict(ref=ref, value=value, sym=sym, fp=fp, lcsc=lcsc,
                      x=x, y=y, rot=rot, nets=nets, bloc=bloc))


_RC = {'R': ('Device:R', 'Resistor_SMD:R_0603_1608Metric'),
       'C': ('Device:C', 'Capacitor_SMD:C_0603_1608Metric')}


def R(ref, value, lcsc, x, y, rot, a, b, bloc, fp=None):
    P(ref, value, _RC['R'][0], fp or _RC['R'][1], lcsc, x, y, rot, {'1': a, '2': b}, bloc)


def C(ref, value, lcsc, x, y, rot, a, b, bloc, fp=None):
    P(ref, value, _RC['C'][0], fp or _RC['C'][1], lcsc, x, y, rot, {'1': a, '2': b}, bloc)


C0805 = 'Capacitor_SMD:C_0805_2012Metric'
C1206 = 'Capacitor_SMD:C_1206_3216Metric'
USBC = 'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12'
TB4 = 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-4-3.5-H_1x04_P3.50mm_Horizontal'
TB3 = 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-3-3.5-H_1x03_P3.50mm_Horizontal'
LED = 'LED_SMD:LED_0603_1608Metric'


def usb(ref, value, x, y, rot, vbus, cc1, cc2, dp, dm, bloc):
    n = {'A1': 'GND', 'A12': 'GND', 'B1': 'GND', 'B12': 'GND', 'S1': 'GND',
         'A4': vbus, 'A9': vbus, 'B4': vbus, 'B9': vbus,
         'A5': cc1, 'B5': cc2, 'A6': dp, 'B6': dp, 'A7': dm, 'B7': dm}
    P(ref, value, 'Connector:USB_C_Receptacle_USB2.0_16P', USBC, 'C165948', x, y, rot, n, bloc)


# ---------------------------------------------------------------- Alimentation USB-C PD
usb('J1', 'USB-C ALIM', -44.3, -6, 270, 'VBUS_PD', 'PD_CC1', 'PD_CC2', 'PD_DP', 'PD_DM', 'alim')
P('U1', 'CH224A', 'Interface_USB:CH224K', 'Package_SO:SSOP-10-1EP_3.9x4.9mm_P1mm_EP2.1x3.3mm',
  'C42459160', -33, -6, 180,
  {'1': 'VBUS_PD', '4': 'PD_DP', '5': 'PD_DM', '6': 'PD_CC2', '7': 'PD_CC1',
   '8': 'VBUS_PD', '9': 'PD_CFG1', '10': 'PD_PG', '11': 'GND'}, 'alim')
C('C1', '1uF 50V', 'C15849', -28.2, -8.6, 90, 'VBUS_PD', 'GND', 'alim')
R('R1', '56k', 'C23206', -36, -11.6, 0, 'PD_CFG1', 'GND', 'alim')
P('JP1', '12V', 'Jumper:SolderJumper_2_Open',
  'Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm', '', -30.5, -12.2, 0,
  {'1': 'PD_CFG1', '2': 'PD_12V'}, 'alim')
R('R2', '43k', 'C23172', -26, -12.2, 90, 'PD_12V', 'GND', 'alim')
P('F1', '2A 24V', 'Device:Polyfuse', 'Fuse:Fuse_1812_4532Metric', 'C18198341', -34, -17, 0,
  {'1': 'VBUS_PD', '2': 'VIN_RAW'}, 'alim')
P('D1', 'SMBJ18A', 'Device:D_TVS', 'Diode_SMD:D_SMB', 'C353379', -27, -22, 90,
  {'1': 'VIN_RAW', '2': 'GND'}, 'alim')
# Démarrage progressif : Q1 monte à environ 1 V/ms, soit 0,1 A dans les 110 uF
# (l'USB-C limite la charge branchée d'un coup à 10 uF). R25 va à PG et non à la
# masse : Q1 reste fermé tant que la tension n'est pas accordée, sinon il serait
# déjà ouvert à 5 V et laisserait passer jusqu'à 4 A au passage à 15 V.
P('Q1', 'AO3407A', 'Transistor_FET:Q_PMOS_GSD', 'Package_TO_SOT_SMD:SOT-23', 'C347478', -20, -27.4, 0,
  {'1': 'GATE', '2': 'VIN_RAW', '3': 'VIN'}, 'alim')
R('R24', '100k', 'C25803', -24.8, -27.4, 90, 'GATE', 'VIN_RAW', 'alim')
R('R25', '100k', 'C25803', -23.5, -30.4, 180, 'GATE', 'PD_PG', 'alim')
C('C27', '1uF 50V', 'C15849', -23, -27.4, 90, 'GATE', 'VIN_RAW', 'alim')
C('C28', '100nF', 'C14663', -19.5, -30.6, 0, 'GATE', 'VIN', 'alim')
P('D6', 'PD OK', 'Device:LED', LED, 'C2286', -40, 6.0, 0, {'1': 'PD_PG', '2': 'LED_PD'}, 'alim')
R('R3', '1k', 'C21190', -36, 6.0, 0, '+3V3', 'LED_PD', 'alim')
R('R4', '100k', 'C25803', -21, -20, 90, 'VIN', 'VIN_SENSE', 'alim')
R('R5', '15k', 'C22809', -18.5, -20, 90, 'VIN_SENSE', 'GND', 'alim')
C('C2', '100nF', 'C14663', 12, 39.2, 0, 'VIN_SENSE', 'GND', 'alim')

# ---------------------------------------------------------------- 5 V et 3,3 V
P('U2', 'AP63205WU', 'Regulator_Switching:AP63205WU', 'Package_TO_SOT_SMD:TSOT-23-6',
  'C2071056', -27, 2, 0,
  {'1': '+5V', '2': 'VIN', '3': 'VIN', '4': 'GND', '5': 'SW', '6': 'BST'}, 'reg')
C('C3', '10uF 50V', 'C13585', -31, 0.6, 90, 'VIN', 'GND', 'reg', C1206)
C('C4', '100nF', 'C14663', -27, -0.7, 0, 'VIN', 'GND', 'reg')
C('C5', '100nF', 'C14663', -26.8, 4.8, 0, 'BST', 'SW', 'reg')
P('L1', '4.7uH', 'Device:L', 'Inductor_SMD:L_Sunlord_SWPA6045S', 'C78804', -21.5, 3.5, 0,
  {'1': 'SW', '2': '+5V'}, 'reg')
C('C6', '22uF', 'C45783', -23.5, -2.5, 270, '+5V', 'GND', 'reg', C0805)
C('C7', '22uF', 'C45783', -20.8, -2.5, 270, '+5V', 'GND', 'reg', C0805)
P('D2', 'SS34', 'Device:D_Schottky', 'Diode_SMD:D_SMA', 'C8678', -23, -8.5, 0,
  {'1': 'SYS5', '2': '+5V'}, 'reg')
P('D3', 'SS34', 'Device:D_Schottky', 'Diode_SMD:D_SMA', 'C8678', -27, 9.2, 0,
  {'1': 'SYS5', '2': 'VBUS_PROG'}, 'reg')
P('U3', 'AP2112K-3.3', 'Regulator_Linear:AP2112K-3.3', 'Package_TO_SOT_SMD:SOT-23-5',
  'C51118', -20.5, 13, 0, {'1': 'SYS5', '2': 'GND', '3': 'SYS5', '5': '+3V3'}, 'reg')
C('C8', '10uF', 'C15850', -23.8, 13, 90, 'SYS5', 'GND', 'reg', C0805)
C('C9', '22uF', 'C45783', -17.2, 13, 90, '+3V3', 'GND', 'reg', C0805)
P('D5', 'ALIM 3V3', 'Device:LED', LED, 'C2286', 22, 3, 0, {'1': 'GND', '2': 'LED_PWR'}, 'reg')
R('R6', '1k', 'C21190', 26, 3, 0, '+3V3', 'LED_PWR', 'reg')

# ---------------------------------------------------------------- USB de programmation
usb('J2', 'USB-C PROG', -44.3, 17, 270, 'VBUS_PROG', 'PR_CC1', 'PR_CC2', 'PR_DP', 'PR_DM', 'prog')
R('R7', '5.1k', 'C23186', -37.5, 22.8, 0, 'PR_CC1', 'GND', 'prog')
R('R8', '5.1k', 'C23186', -37.5, 11.2, 0, 'PR_CC2', 'GND', 'prog')
P('U4', 'USBLC6-2SC6', 'Power_Protection:USBLC6-2SC6', 'Package_TO_SOT_SMD:SOT-23-6',
  'C7519', -34, 17, 0,
  {'1': 'PR_DM', '2': 'GND', '3': 'PR_DP', '4': 'USB_DP', '5': 'VBUS_PROG', '6': 'USB_DM'}, 'prog')
C('C10', '100nF', 'C14663', -30.6, 17, 90, 'VBUS_PROG', 'GND', 'prog')

# ---------------------------------------------------------------- ESP32-S3
P('U5', 'ESP32-S3-WROOM-1-N16R8', 'RF_Module:ESP32-S3-WROOM-1', 'RF_Module:ESP32-S3-WROOM-1',
  'C2913202', 0, 35.25, 0,
  {'1': 'GND', '2': '+3V3', '3': 'ESP_EN', '4': 'STEP', '5': 'DIR', '6': 'TMC_EN',
   '7': 'TMC_TX', '8': 'TMC_RX', '9': 'TMC_DIAG', '10': 'LIDAR_PWM', '11': 'LIDAR_RX',
   '12': 'SDA', '13': 'USB_DM', '14': 'USB_DP', '17': 'SCL', '18': 'IMU_INT',
   '23': 'LED', '27': 'BOOT', '31': 'IO38', '32': 'IO39', '36': 'RXD0', '37': 'TXD0',
   '38': 'ENDSTOP', '39': 'VIN_SENSE', '40': 'GND', '41': 'GND'}, 'mcu')
C('C11', '22uF', 'C45783', -12, 41.0, 180, '+3V3', 'GND', 'mcu', C0805)
C('C12', '100nF', 'C14663', -11.4, 39.1, 180, '+3V3', 'GND', 'mcu')
R('R9', '10k', 'C25804', -12, 37.4, 0, '+3V3', 'ESP_EN', 'mcu')
C('C13', '1uF', 'C15849', -12, 35.6, 180, 'ESP_EN', 'GND', 'mcu')
P('SW1', 'RESET', 'Switch:SW_Push', 'Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A', 'C318884',
  18, 34, 0, {'1': 'ESP_EN', '2': 'GND'}, 'mcu')
P('SW2', 'BOOT', 'Switch:SW_Push', 'Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A', 'C318884',
  18, 26, 0, {'1': 'BOOT', '2': 'GND'}, 'mcu')
R('R10', '10k', 'C25804', 12.5, 24, 90, '+3V3', 'BOOT', 'mcu')
P('D4', 'ETAT', 'Device:LED', LED, 'C2286', 22, 6, 0, {'1': 'GND', '2': 'LED_A'}, 'mcu')
R('R11', '1k', 'C21190', 26, 6, 0, 'LED', 'LED_A', 'mcu')
P('J9', 'EXTENSION', 'Connector_Generic:Conn_01x06',
  'Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical', '', 31, 27, 0,
  {'1': 'GND', '2': '+3V3', '3': 'TXD0', '4': 'RXD0', '5': 'IO38', '6': 'IO39'}, 'mcu')

# ---------------------------------------------------------------- Centrale inertielle
P('U6', 'LSM6DS3TR-C', 'Sensor_Motion:LSM6DS3',
  'Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y', 'C967633', 22, 14, 0,
  {'1': 'GND', '2': 'GND', '3': 'GND', '4': 'IMU_INT', '5': '+3V3', '6': 'GND', '7': 'GND',
   '8': '+3V3', '12': '+3V3', '13': 'SCL', '14': 'SDA'}, 'imu')
C('C14', '100nF', 'C14663', 26, 15.5, 90, '+3V3', 'GND', 'imu')
C('C15', '100nF', 'C14663', 22, 10.6, 0, '+3V3', 'GND', 'imu')
R('R12', '4.7k', 'C23162', 19.6, 19, 90, '+3V3', 'SDA', 'imu')
R('R13', '4.7k', 'C23162', 22.4, 19, 90, '+3V3', 'SCL', 'imu')

# ---------------------------------------------------------------- Pilote moteur TMC2209
P('U7', 'TMC2209-LA', 'Driver_Motor:TMC2209-LA',
  'Package_DFN_QFN:VQFN-28-1EP_5x5mm_P0.5mm_EP3.7x3.7mm_ThermalVias', 'C2150710', -2, -27, 180,
  {'1': 'MOT_B2', '2': 'TMC_EN', '3': 'GND', '4': 'CPO', '5': 'CPI', '6': 'VCP', '7': 'GND',
   '8': '5VOUT', '9': 'GND', '10': 'GND', '11': 'TMC_DIAG', '13': 'GND', '14': 'TMC_RX',
   '15': '+3V3', '16': 'STEP', '17': 'TMC_VREF', '18': 'GND', '19': 'DIR', '20': 'GND',
   '21': 'MOT_A2', '22': 'VIN', '23': 'BRA', '24': 'MOT_A1', '26': 'MOT_B1', '27': 'BRB',
   '28': 'VIN', '29': 'GND'}, 'moteur')
C('C16', '22nF 50V', 'C21122', 2.3, -26.75, 270, 'CPI', 'CPO', 'moteur')
C('C17', '100nF', 'C14663', 2.7, -24.4, 0, 'VCP', 'VIN', 'moteur')
C('C18', '4.7uF', 'C19666', 0.4, -22.5, 0, '5VOUT', 'GND', 'moteur')
C('C19', '100nF', 'C14663', -6.6, -24.7, 180, '+3V3', 'GND', 'moteur')
# 3,3 V x 15/(4,7+15) = 2,5 V : pleine échelle, quel que soit le firmware
R('R14', '4.7k', 'C23162', -10.5, -26, 90, '+3V3', 'TMC_VREF', 'moteur')
R('R15', '15k', 'C22809', -12.8, -26, 90, 'TMC_VREF', 'GND', 'moteur')
C('C26', '100nF', 'C14663', -7.8, -26.9, 180, 'TMC_VREF', 'GND', 'moteur')
C('C20', '100nF', 'C14663', -6.4, -29.9, 180, 'VIN', 'GND', 'moteur')
C('C21', '100nF', 'C14663', 2.4, -29.9, 0, 'VIN', 'GND', 'moteur')
# l'ondulation du moteur (~0,37 A) dépasse ce que C22 supporte seul
C('C29', '10uF 50V', 'C13585', -9, -33, 270, 'VIN', 'GND', 'moteur', C1206)
C('C30', '10uF 50V', 'C13585', 4.4, -34, 270, 'VIN', 'GND', 'moteur', C1206)
R('R16', '0.11R', 'C2934288', -4.6, -34.5, 270, 'BRA', 'GND', 'moteur', 'Resistor_SMD:R_1206_3216Metric')
R('R17', '0.11R', 'C2934288', 0.8, -34.5, 270, 'BRB', 'GND', 'moteur', 'Resistor_SMD:R_1206_3216Metric')
P('C22', '100uF 35V', 'Device:C_Polarized', 'Capacitor_SMD:CP_Elec_6.3x7.7', 'C88744',
  8, -28, 90, {'1': 'VIN', '2': 'GND'}, 'moteur')
R('R18', '10k', 'C25804', 14, -25, 90, '+3V3', 'TMC_EN', 'moteur')
R('R19', '1k', 'C21190', 4.5, -18.8, 0, 'TMC_TX', 'TMC_RX', 'moteur')

MOT = {'1': 'MOT_A1', '2': 'MOT_A2', '3': 'MOT_B1', '4': 'MOT_B2'}
P('J3', 'MOTEUR (bornier)', 'Connector:Screw_Terminal_01x04', TB4, 'C2757925',
  -20, -43, 0, MOT, 'moteur')
P('J4', 'MOTEUR (XH)', 'Connector_Generic:Conn_01x04',
  'Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical', 'C144395', 3, -43, 0, MOT, 'moteur')

# ---------------------------------------------------------------- LiDAR (1 TX, 2 PWM, 3 GND, 4 5 V)
LID = {'1': 'LIDAR_TX', '2': 'LIDAR_PWM_OUT', '3': 'GND', '4': '+5V'}
P('J5', 'LIDAR (bornier)', 'Connector:Screw_Terminal_01x04', TB4, 'C2757925',
  43, -4, 90, LID, 'lidar')
P('J6', 'LIDAR (ZH)', 'Connector_Generic:Conn_01x04',
  'Connector_JST:JST_ZH_B4B-ZR_1x04_P1.50mm_Vertical', 'C2845552', 30, -2, 90, LID, 'lidar')
R('R20', '1k', 'C21190', 25, -1, 0, 'LIDAR_RX', 'LIDAR_TX', 'lidar')
R('R21', '1k', 'C21190', 25, -3.4, 0, 'LIDAR_PWM', 'LIDAR_PWM_OUT', 'lidar')
C('C23', '10uF', 'C15850', 25.5, -6.4, 0, '+5V', 'GND', 'lidar', C0805)
C('C24', '100nF', 'C14663', 25.5, -8.8, 0, '+5V', 'GND', 'lidar')

# ---------------------------------------------------------------- Fin de course
END = {'1': 'END_IN', '2': 'GND', '3': '+3V3'}
P('J7', 'FIN DE COURSE (bornier)', 'Connector:Screw_Terminal_01x03', TB3, 'C466971',
  43, -21, 90, END, 'butee')
P('J8', 'FIN DE COURSE (XH)', 'Connector_Generic:Conn_01x03',
  'Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical', 'C144394', 30, -20, 90, END, 'butee')
# 1,5 mA dans le contact : 0,33 mA serait peu pour un microrupteur ordinaire
R('R22', '2.2k', 'C4190', 24, -15, 90, '+3V3', 'END_IN', 'butee')
R('R23', '1k', 'C21190', 24, -19.5, 90, 'END_IN', 'ENDSTOP', 'butee')
C('C25', '100nF', 'C14663', 21.5, -19.5, 90, 'ENDSTOP', 'GND', 'butee')

# ---------------------------------------------------------------- Fixations M3
for i, (hx, hy) in enumerate([(-33.5, 33.5), (33.5, 33.5), (-33.5, -33.5), (33.5, -33.5)], 1):
    P('H%d' % i, 'M3', 'Mechanical:MountingHole', 'MountingHole:MountingHole_3.2mm_M3', '',
      hx, hy, 0, {}, 'meca')
