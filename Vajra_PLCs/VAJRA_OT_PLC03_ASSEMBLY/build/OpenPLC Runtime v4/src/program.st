PROGRAM main
  VAR
    System_Running : BOOL;
    Picking : BOOL;
    Moving : BOOL;
    Placing : BOOL;
  END_VAR
  VAR
    Start_Button AT %IX0.0 : BOOL;
    Stop_Button AT %IX0.1 : BOOL;
    Part_Detected AT %IX0.2 : BOOL;
    Pick_Done AT %IX0.3 : BOOL;
    Move_Done AT %IX0.4 : BOOL;
    Place_Done AT %IX0.5 : BOOL;
    Reset_Button AT %IX0.6 : BOOL;
    Robot_Enable AT %QX0.0 : BOOL;
    Gripper AT %QX0.1 : BOOL;
    Arm_Forward AT %QX0.2 : BOOL;
    Arm_Back AT %QX0.3 : BOOL;
    Running_Lamp AT %QX0.4 : BOOL;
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


CONFIGURATION Config0

  RESOURCE Res0 ON PLC
    TASK task0(INTERVAL := T#20ms,PRIORITY := 1);
    PROGRAM instance0 WITH task0 : main;
  END_RESOURCE
END_CONFIGURATION
