# protocol3270/constants.py

CMD_ERASE_WRITE = b'\x7e'
CMD_WRITE = b'\xf1'
WCC_UNLOCK_KB = b'\xc3'
ORDER_SBA = b'\x11'
ORDER_SF = b'\x1d'
ORDER_IC = b'\x13'

AID_ENTER = 0x7d
AID_PF1   = 0xf1
AID_PF2   = 0xf2
AID_PF3   = 0xf3
AID_PF4   = 0xf4
AID_PF5   = 0xf5
AID_PF6   = 0xf6
AID_PF7   = 0xf7
AID_PF8   = 0xf8
AID_PF9   = 0xf9
AID_PF10  = 0x7a
AID_PF11  = 0x7b
AID_PF12  = 0x7c

ATTR_PROTECTED          = b'\xf0'
ATTR_PROTECTED_INTENSE  = b'\xf8'   # bold/bright on most emulators
ATTR_PROTECTED_NORMAL   = b'\xe0'
ATTR_UNPROTECTED        = b'\xc1'
ATTR_UNPROTECTED_HIDDEN = b'\xcc'

TELNET_EOR = b'\xff\xef'
