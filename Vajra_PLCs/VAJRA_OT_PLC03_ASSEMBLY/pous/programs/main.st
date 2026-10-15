PROGRAM main
VAR
    // =================================================
    // INPUTS
    // =================================================

    Start_Button   : BOOL AT %IX0.0 := FALSE;
    Stop_Button    : BOOL AT %IX0.1 := FALSE;
    Part_Detected  : BOOL AT %IX0.2 := FALSE;
    Pick_Done      : BOOL AT %IX0.3 := FALSE;
    Move_Done      : BOOL AT %IX0.4 := FALSE;
    Place_Done     : BOOL AT %IX0.5 := FALSE;
    Reset_Button   : BOOL AT %IX0.6 := FALSE;


    // =================================================
    // OUTPUTS
    // =================================================

    Robot_Enable   : BOOL AT %QX0.0 := FALSE;
    Gripper        : BOOL AT %QX0.1 := FALSE;
    Arm_Forward    : BOOL AT %QX0.2 := FALSE;
    Arm_Back       : BOOL AT %QX0.3 := FALSE;
    Running_Lamp   : BOOL AT %QX0.4 := FALSE;


    // =================================================
    // INTERNAL STATE
    // =================================================

    System_Running : BOOL := FALSE;
    Picking        : BOOL := FALSE;
    Moving         : BOOL := FALSE;
    Placing        : BOOL := FALSE;

END_VAR

// =====================================================
// PLC-03 ROBOTIC ASSEMBLY CONTROLLER
// =====================================================


// =====================================================
// STOP / RESET
// =====================================================

IF Stop_Button OR Reset_Button THEN

    System_Running := FALSE;

    Picking := FALSE;
    Moving := FALSE;
    Placing := FALSE;

END_IF;


// =====================================================
// START SYSTEM
// =====================================================

IF Start_Button AND NOT Stop_Button THEN
    System_Running := TRUE;
END_IF;


// =====================================================
// ROBOTIC ASSEMBLY SEQUENCE
// =====================================================

IF System_Running THEN


    // =================================================
    // STEP 1: WAIT FOR PART
    // =================================================

    IF NOT Picking AND NOT Moving AND NOT Placing THEN

        Robot_Enable := TRUE;
        Gripper := FALSE;
        Arm_Forward := FALSE;
        Arm_Back := TRUE;

        IF Part_Detected THEN
            Picking := TRUE;
        END_IF;

    END_IF;


    // =================================================
    // STEP 2: PICK PART
    // =================================================

    IF Picking THEN

        Robot_Enable := TRUE;
        Arm_Back := FALSE;
        Arm_Forward := TRUE;
        Gripper := TRUE;

        IF Pick_Done THEN
            Picking := FALSE;
            Moving := TRUE;
        END_IF;

    END_IF;


    // =================================================
    // STEP 3: MOVE PART
    // =================================================

    IF Moving THEN

        Robot_Enable := TRUE;
        Arm_Forward := TRUE;
        Gripper := TRUE;

        IF Move_Done THEN
            Moving := FALSE;
            Placing := TRUE;
        END_IF;

    END_IF;


    // =================================================
    // STEP 4: PLACE PART
    // =================================================

    IF Placing THEN

        Robot_Enable := TRUE;
        Arm_Forward := FALSE;
        Arm_Back := TRUE;
        Gripper := FALSE;

        IF Place_Done THEN
            Placing := FALSE;
        END_IF;

    END_IF;


ELSE

    // =================================================
    // SYSTEM STOPPED
    // =================================================

    Robot_Enable := FALSE;
    Gripper := FALSE;
    Arm_Forward := FALSE;
    Arm_Back := FALSE;

END_IF;


// =====================================================
// RUNNING INDICATOR
// =====================================================

Running_Lamp := System_Running;

END_PROGRAM