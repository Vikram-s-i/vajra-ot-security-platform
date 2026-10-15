PROGRAM main
  VAR
    StartButton AT %IX0.0 : BOOL;
    StopButton AT %IX0.1 : BOOL;
    EmergencyStop AT %IX0.2 : BOOL;
    ConveyorMotor AT %QX0.0 : BOOL;
    ConveyorRunning AT %QX0.1 : BOOL;
  END_VAR

  IF EmergencyStop THEN
      ConveyorMotor := FALSE;
  ELSIF StopButton THEN
      ConveyorMotor := FALSE;
  ELSIF StartButton THEN
      ConveyorMotor := TRUE;
  END_IF;

  ConveyorRunning := ConveyorMotor;
END_PROGRAM


CONFIGURATION Config0

  RESOURCE Res0 ON PLC
    TASK task0(INTERVAL := T#20ms,PRIORITY := 1);
    PROGRAM instance0 WITH task0 : main;
  END_RESOURCE
END_CONFIGURATION
