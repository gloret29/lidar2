"""Description unique de la carte porteuse : composants, liaisons et placement.

Carte 2 couches de 84 x 62 mm. JLCPCB pose les pièces du champ lcsc et les SUPPORTS ;
les autres (champ achat) sont à souder ou à enficher soi-même.
Les modules (ESP32-S3, TMC2209, MPU6050, convertisseur 5 V) s'enfichent.
Repère : origine au centre, x vers la droite, y vers le haut, vue de dessus, en mm.
"""

L, H = 84, 62
ENCOCHE = (32, -21)            # coin bas droit retiré : passage d'un pilier du boîtier
TROUS = [(-38, 27), (38, 27), (-38, -16), (36.5, -15.5)]

PARTS = []


def P(ref, value, sym, fp, x, y, rot, nets, bloc, achat='', lcsc=''):
    PARTS.append(dict(ref=ref, value=value, sym=sym, fp=fp, lcsc=lcsc, achat=achat,
                      x=x, y=y, rot=rot, nets=nets, bloc=bloc))


def num(*nets):
    return {str(i): n for i, n in enumerate(nets, 1) if n}


BORNIER = 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal'
SOC = 'Connector_PinSocket_2.54mm:PinSocket_1x%02d_P2.54mm_Vertical'


def bornier(ref, value, rang, gauche, droite, bloc):
    # fils vers le haut de la carte : la broche 1 est à droite
    P(ref, value, 'Connector:Screw_Terminal_01x02', BORNIER, -26.2 + 10.16 * rang, 26.4, 180,
      num(droite, gauche), bloc, lcsc='C474952')


CODES = {'1k': 'C21190', '2.2k': 'C4190', '10k': 'C25804', '15k': 'C22809', '100k': 'C25803'}


def R(ref, value, x, a, b, bloc, y=-9):
    P(ref, value, 'Device:R', 'Resistor_SMD:R_0603_1608Metric', x, y, 270, num(a, b), bloc, lcsc=CODES[value])


def C(ref, x, y, rot, a, b, bloc):
    P(ref, '100nF', 'Device:C', 'Capacitor_SMD:C_0603_1608Metric', x, y, rot, num(a, b), bloc, lcsc='C14663')


def CM(ref, value, code, x, y, rot, a, b, bloc):
    P(ref, value, 'Device:C', 'Capacitor_SMD:C_1206_3216Metric', x, y, rot, num(a, b), bloc, lcsc=code)


# ---------------------------------------------------------------- Alimentation 12 V
P('J1', 'JACK 12V', 'Connector:Barrel_Jack_Switch', 'Connector_BarrelJack:BarrelJack_Horizontal',
  28.2, 7, 180, num('VIN_RAW', 'GND', 'GND'), 'alim', lcsc='C111567')
bornier('J2', '12V (bornier)', 5, 'VIN_RAW', 'GND', 'alim')
P('D1', 'SS34', 'Device:D_Schottky', 'Diode_SMD:D_SMA', 25.5, 17.4, 0, num('VM', 'VIN_RAW'), 'alim', lcsc='C8678')
P('C1', '220uF 25V', 'Device:C_Polarized', 'Capacitor_SMD:CP_Elec_6.3x7.7', -7.2, 13.5, 180,
  num('VM', 'GND'), 'alim', lcsc='C4747974')
R('R5', '100k', 10, 'VIN_SENSE', 'VM', 'alim')
R('R6', '15k', 13.5, 'VIN_SENSE', 'GND', 'alim')
C('C3', 13.5, -14, 0, 'VIN_SENSE', 'GND', 'alim')

# ---------------------------------------------------------------- 5 V : l'un OU l'autre
P('U3', '5V 3 BROCHES', 'Regulator_Switching:R-78B5.0-2.0',
  'Converter_DCDC:Converter_DCDC_RECOM_R-78B-2.0_THT', 20.7, 5.8, 90,
  num('VM', 'GND', '+5V'), 'reg', 'variante : convertisseur K7805-1000 ou équivalent')
P('J9', 'MODULE 5V', 'Connector_Generic:Conn_01x04', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
  38.5, 0, 0, num('VM', 'GND', 'GND', '+5V'), 'reg', '4 fils vers le module 12 V -> 5 V')
CM('C7', '10uF 50V', 'C13585', 22.5, 0.6, 0, 'VM', 'GND', 'reg')
CM('C5', '22uF 25V', 'C12891', -8, 5.6, 180, '+5V', 'GND', 'reg')
CM('C8', '22uF 25V', 'C12891', -8, 2.4, 180, '+5V', 'GND', 'reg')
P('D2', 'SS34', 'Device:D_Schottky', 'Diode_SMD:D_SMA', -30.5, -9.6, 270, num('ESP5V', '+5V'), 'reg', lcsc='C8678')

# ---------------------------------------------------------------- ESP32-S3 DevKitC-1, USB à gauche
ESP_G = num('+3V3', '+3V3', None, 'STEP', 'DIR', 'TMC_EN', 'TMC_TX', 'TMC_RX', None, 'LIDAR_PWM',
            'LIDAR_RX', 'SDA', None, None, 'SCL', None, None, None, None, None, 'ESP5V', 'GND')
ESP_D = num('GND', None, None, 'VIN_SENSE', 'ENDSTOP', *[None] * 15, 'GND', 'GND')
X1 = 17.34
for ref, val, y, nets in [('J10', 'ESP32 cote 3V3', -3.8, ESP_G),
                          ('J11', 'ESP32 large 25.4', -29.2, ESP_D),
                          ('J12', 'ESP32 etroit 22.9', -26.66, ESP_D)]:
    P(ref, val, 'Connector_Generic:Conn_01x22', SOC % 22, X1, y, 270, nets, 'mcu',
      *(('variante, à laisser vide',) if ref == 'J12' else ('', 'C41376161')))

# ---------------------------------------------------------------- MPU6050 (GY-521)
P('U2', 'MPU6050 GY-521', 'Connector_Generic:Conn_01x08', SOC % 8, -37.9, 3.5, 90,
  num('+3V3', 'GND', 'SCL', 'SDA', None, None, 'GND', None), 'imu', 'module GY-521, soudé directement')

# ---------------------------------------------------------------- TMC2209 (format StepStick)
# 3 M2B, 4 M2A, 5 M1A, 6 M1B ; 12 PDN (UART), 13 USART et 14 CLK non reliées
P('U1', 'TMC2209', 'Driver_Motor:Pololu_Breakout_A4988', 'Module:Pololu_Breakout-16_15.2x20.3mm',
  16.89, 17, 270,
  {'1': 'GND', '2': '+3V3', '3': 'MOT_B2', '4': 'MOT_B1', '5': 'MOT_A1', '6': 'MOT_A2', '7': 'GND',
   '8': 'VM', '9': 'TMC_EN', '10': 'GND', '11': 'GND', '12': 'TMC_RX', '15': 'STEP', '16': 'DIR'},
  'moteur', 'module TMC2209, à enficher')
# barrettes femelles 8 points du TMC2209 : repère, code LCSC, centre x, y
SUPPORTS = [('U1A', 'C27438', 8.0, 17), ('U1B', 'C27438', 8.0, 4.3)]
C('C2', 0.4, 14.7, 0, 'VM', 'GND', 'moteur')
CM('C6', '10uF 50V', 'C13585', 0.4, 12.2, 0, 'VM', 'GND', 'moteur')
R('R1', '10k', 6.5, 'TMC_EN', '+3V3', 'moteur')
R('R4', '1k', 3, 'TMC_TX', 'TMC_RX', 'moteur')
bornier('J3', 'MOTEUR A', 3, 'MOT_A2', 'MOT_A1', 'moteur')
bornier('J4', 'MOTEUR B', 4, 'MOT_B1', 'MOT_B2', 'moteur')

# ---------------------------------------------------------------- LiDAR
bornier('J5', 'LIDAR 1', 0, '+5V', 'GND', 'lidar')
bornier('J6', 'LIDAR 2', 1, 'LIDAR_PWM_OUT', 'LIDAR_TX', 'lidar')
R('R2', '1k', -9, 'LIDAR_RX', 'LIDAR_TX', 'lidar')
R('R3', '1k', -5.5, 'LIDAR_PWM', 'LIDAR_PWM_OUT', 'lidar')

# ---------------------------------------------------------------- Fin de course (contact NF)
bornier('J7', 'FIN DE COURSE', 2, 'END_IN', 'GND', 'butee')
R('R7', '2.2k', -13, '+3V3', 'END_IN', 'butee')
R('R8', '1k', -16.5, 'ENDSTOP', 'END_IN', 'butee')
C('C4', -16.5, -14, 0, 'ENDSTOP', 'GND', 'butee')

for i, (hx, hy) in enumerate(TROUS, 1):
    P('H%d' % i, 'M3', 'Mechanical:MountingHole', 'MountingHole:MountingHole_3.2mm_M3', hx, hy, 0, {}, 'meca')
