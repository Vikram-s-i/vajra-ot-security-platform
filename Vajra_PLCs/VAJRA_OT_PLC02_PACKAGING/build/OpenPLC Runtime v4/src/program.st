PROGRAM main
  VAR
    Filling : BOOL;
    Sealing : BOOL;
    Ejecting : BOOL;
    System_Running : BOOL;
  END_VAR
  VAR
    Start_Button AT %IX0.0 : BOOL;
    Stop_Button AT %IX0.1 : BOOL;
    Package_Sensor AT %IX0.2 : BOOL;
    Fill_Done AT %IX0.3 : BOOL;
    Seal_Done AT %IX0.4 : BOOL;
    Reset_Button AT %IX0.5 : BOOL;
    Package_Clear AT %IX0.6 : BOOL;
    Conveyor AT %QX0.0 : BOOL;
    Fill_Valve AT %QX0.1 : BOOL;
    Sealer AT %QX0.2 : BOOL;
    Ejector AT %QX0.3 : BOOL;
    Running_Lamp AT %QX0.4 : BOOL;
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


CONFIGURATION Config0

  RESOURCE Res0 ON PLC
    TASK task0(INTERVAL := T#20ms,PRIORITY := 1);
    PROGRAM instance0 WITH task0 : main;
  END_RESOURCE
END_CONFIGURATION
