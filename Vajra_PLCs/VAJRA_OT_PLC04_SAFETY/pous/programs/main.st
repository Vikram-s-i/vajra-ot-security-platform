PROGRAM main
VAR

    // =================================================
    // INPUTS
    // =================================================
    Enable_Button    : BOOL AT %IX0.0 := FALSE;
    E_Stop           : BOOL AT %IX0.1 := FALSE;
    Guard_Closed     : BOOL AT %IX0.2 := TRUE;
    Reset_Button     : BOOL AT %IX0.3 := FALSE;
    Fault_Sensor     : BOOL AT %IX0.4 := FALSE;


    // =================================================
    // OUTPUTS
    // =================================================
    Motor_Enable     : BOOL AT %QX0.0 := FALSE;
    Safety_Relay     : BOOL AT %QX0.1 := FALSE;
    Alarm             : BOOL AT %QX0.2 := FALSE;
    Ready_Lamp        : BOOL AT %QX0.3 := FALSE;
    Fault_Lamp        : BOOL AT %QX0.4 := FALSE;


    // =================================================
    // INTERNAL STATE
    // =================================================
    Safety_OK         : BOOL := FALSE;
    System_Enabled    : BOOL := FALSE;
    Fault_State       : BOOL := FALSE;


    // =================================================
    // DEBUG / MONITOR VARIABLES
    // =================================================

    // Inputs
    MON_Enable_Button : BOOL := FALSE;
    MON_E_Stop        : BOOL := FALSE;
    MON_Guard_Closed  : BOOL := FALSE;
    MON_Reset_Button  : BOOL := FALSE;
    MON_Fault_Sensor  : BOOL := FALSE;

    // Outputs
    MON_Motor_Enable  : BOOL := FALSE;
    MON_Safety_Relay  : BOOL := FALSE;
    MON_Alarm         : BOOL := FALSE;
    MON_Ready_Lamp    : BOOL := FALSE;
    MON_Fault_Lamp    : BOOL := FALSE;

    // Internal
    MON_Safety_OK     : BOOL := FALSE;
    MON_System_Enabled : BOOL := FALSE;
    MON_Fault_State   : BOOL := FALSE;

END_VAR

// =====================================================
// PLC-04 SAFETY / INTERLOCK CONTROLLER
// =====================================================


// =================================================
// SAFETY CONDITION
// =================================================

Safety_OK := NOT E_Stop
             AND Guard_Closed
             AND NOT Fault_Sensor;


// =================================================
// EMERGENCY / FAULT DETECTION
// =================================================

IF E_Stop OR NOT Guard_Closed OR Fault_Sensor THEN

    Fault_State := TRUE;
    System_Enabled := FALSE;

END_IF;


// =================================================
// FAULT RESET
// =================================================

IF Reset_Button AND Safety_OK THEN

    Fault_State := FALSE;

END_IF;


// =================================================
// SYSTEM ENABLE
// =================================================

IF Enable_Button AND Safety_OK AND NOT Fault_State THEN

    System_Enabled := TRUE;

END_IF;


// =================================================
// MOTOR / SAFETY RELAY CONTROL
// =================================================

IF System_Enabled
   AND Safety_OK
   AND NOT Fault_State THEN

    Motor_Enable := TRUE;
    Safety_Relay := TRUE;

ELSE

    Motor_Enable := FALSE;
    Safety_Relay := FALSE;

END_IF;


// =================================================
// STATUS INDICATORS
// =================================================

IF Fault_State THEN

    Alarm := TRUE;
    Fault_Lamp := TRUE;
    Ready_Lamp := FALSE;

ELSIF System_Enabled AND Safety_OK THEN

    Alarm := FALSE;
    Fault_Lamp := FALSE;
    Ready_Lamp := TRUE;

ELSE

    Alarm := FALSE;
    Fault_Lamp := FALSE;
    Ready_Lamp := FALSE;

END_IF;


// =================================================
// DEBUG / MONITOR
// =================================================

// -------- INPUTS --------

MON_Enable_Button := Enable_Button;
MON_E_Stop        := E_Stop;
MON_Guard_Closed  := Guard_Closed;
MON_Reset_Button  := Reset_Button;
MON_Fault_Sensor  := Fault_Sensor;


// -------- OUTPUTS --------

MON_Motor_Enable  := Motor_Enable;
MON_Safety_Relay  := Safety_Relay;
MON_Alarm         := Alarm;
MON_Ready_Lamp    := Ready_Lamp;
MON_Fault_Lamp    := Fault_Lamp;


// -------- INTERNAL STATE --------

MON_Safety_OK       := Safety_OK;
MON_System_Enabled  := System_Enabled;
MON_Fault_State     := Fault_State;

END_PROGRAM