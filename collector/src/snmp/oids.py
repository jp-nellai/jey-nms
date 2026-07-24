"""Standard SNMP OIDs for network device monitoring."""

# System group (SNMPv2-MIB)
SYS_DESCR = "1.3.6.1.2.1.1.1.0"
SYS_UPTIME = "1.3.6.1.2.1.1.3.0"
SYS_NAME = "1.3.6.1.2.1.1.5.0"
SYS_LOCATION = "1.3.6.1.2.1.1.6.0"

# Interface table (IF-MIB)
IF_NUMBER = "1.3.6.1.2.1.2.1.0"
IF_DESCR = "1.3.6.1.2.1.2.2.1.2"
IF_TYPE = "1.3.6.1.2.1.2.2.1.3"
IF_SPEED = "1.3.6.1.2.1.2.2.1.5"
IF_ADMIN_STATUS = "1.3.6.1.2.1.2.2.1.7"
IF_OPER_STATUS = "1.3.6.1.2.1.2.2.1.8"
IF_IN_OCTETS = "1.3.6.1.2.1.2.2.1.10"
IF_OUT_OCTETS = "1.3.6.1.2.1.2.2.1.16"
IF_IN_ERRORS = "1.3.6.1.2.1.2.2.1.14"
IF_OUT_ERRORS = "1.3.6.1.2.1.2.2.1.20"

# Host resources (HOST-RESOURCES-MIB)
HR_PROCESSOR_LOAD = "1.3.6.1.2.1.25.3.3.1.2"
HR_STORAGE_USED = "1.3.6.1.2.1.25.2.3.1.6"
HR_STORAGE_SIZE = "1.3.6.1.2.1.25.2.3.1.5"

# Interface oper status values
IF_OPER_UP = 1
IF_OPER_DOWN = 2

# Poll targets grouped by category
SYSTEM_OIDS = {
    "sys_descr": SYS_DESCR,
    "sys_uptime": SYS_UPTIME,
    "sys_name": SYS_NAME,
    "sys_location": SYS_LOCATION,
}

INTERFACE_TABLE_OIDS = {
    "if_descr": IF_DESCR,
    "if_type": IF_TYPE,
    "if_speed": IF_SPEED,
    "if_admin_status": IF_ADMIN_STATUS,
    "if_oper_status": IF_OPER_STATUS,
    "if_in_octets": IF_IN_OCTETS,
    "if_out_octets": IF_OUT_OCTETS,
    "if_in_errors": IF_IN_ERRORS,
    "if_out_errors": IF_OUT_ERRORS,
}
