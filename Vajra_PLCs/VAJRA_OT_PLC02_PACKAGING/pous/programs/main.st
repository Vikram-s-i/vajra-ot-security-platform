PROGRAM main
VAR
    // ===== INPUTS =====
    Start_Button  : BOOL AT %IX0.0 := FALSE;
    Stop_Button   : BOOL AT %IX0.1 := FALSE;
    Package_Sensor : BOOL AT %IX0.2 := FALSE;
    Fill_Done     : BOOL AT %IX0.3 := FALSE;
    Seal_Done     : BOOL AT %IX0.4 := FALSE;
    Reset_Button  : BOOL AT %IX0.5 := FALSE;
    Package_Clear : BOOL AT %IX0.6 := TRUE;

    // ===== OUTPUTS =====
    Conveyor      : BOOL AT %QX0.0 := FALSE;
    Fill_Valve    : BOOL AT %QX0.1 := FALSE;
    Sealer        : BOOL AT %QX0.2 := FALSE;
    Ejector       : BOOL AT %QX0.3 := FALSE;
    Running_Lamp  : BOOL AT %QX0.4 := FALSE;

    // ===== INTERNAL STATE =====
    Filling       : BOOL := FALSE;
    Sealing       : BOOL := FALSE;
    Ejecting      : BOOL := FALSE;
    System_Running : BOOL := FALSE;
    
END_VAR

// =====================================================
// PLC-02 PACKAGING CONTROLLER
// =====================================================

// -------- STOP / RESET --------

IF Stop_Button OR Reset_Button THEN

    System_Running := FALSE;

    Filling := FALSE;
    Sealing := FALSE;
    Ejecting := FALSE;

END_IF;


// -------- START SYSTEM --------

IF Start_Button AND NOT Stop_Button THEN
    System_Running := TRUE;
END_IF;


// =====================================================
// PACKAGING SEQUENCE
// =====================================================

IF System_Running THEN

    // ---------------------------------------------
    // STEP 1: WAIT FOR PACKAGE
    // ---------------------------------------------

    IF NOT Filling AND NOT Sealing AND NOT Ejecting THEN

        Conveyor := TRUE;
        Fill_Valve := FALSE;
        Sealer := FALSE;
        Ejector := FALSE;

        IF Package_Sensor THEN
            Filling := TRUE;
        END_IF;

    END_IF;


    // ---------------------------------------------
    // STEP 2: FILL PACKAGE
    // ---------------------------------------------

    IF Filling THEN

        Conveyor := FALSE;
        Fill_Valve := TRUE;

        IF Fill_Done THEN
            Filling := FALSE;
            Sealing := TRUE;
        END_IF;

    END_IF;


    // ---------------------------------------------
    // STEP 3: SEAL PACKAGE
    // ---------------------------------------------

    IF Sealing THEN

        Fill_Valve := FALSE;
        Sealer := TRUE;

        IF Seal_Done THEN
            Sealing := FALSE;
            Ejecting := TRUE;
        END_IF;

    END_IF;


    // ---------------------------------------------
    // STEP 4: EJECT PACKAGE
    // ---------------------------------------------

    IF Ejecting THEN

        Sealer := FALSE;
        Conveyor := TRUE;
        Ejector := TRUE;

        IF Package_Clear THEN
            Ejecting := FALSE;
        END_IF;
    END_IF;

ELSE

    // =================================================
    // SYSTEM STOPPED
    // =================================================

    Conveyor := FALSE;
    Fill_Valve := FALSE;
    Sealer := FALSE;
    Ejector := FALSE;

END_IF;


// =====================================================
// RUNNING INDICATOR
// =====================================================

Running_Lamp := System_Running;

END_PROGRAM