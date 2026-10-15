PROGRAM main
VAR
    StartButton : BOOL AT %IX0.0 := FALSE;
    StopButton : BOOL AT %IX0.1 := FALSE;
    EmergencyStop : BOOL AT %IX0.2 := FALSE;
    
    ConveyorMotor : BOOL AT %QX0.0 := FALSE;
    ConveyorRunning : BOOL AT %QX0.1 := FALSE;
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