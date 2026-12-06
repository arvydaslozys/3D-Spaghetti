from enum import Enum

class FailureAction(Enum):
    SEND_COMMAND_AFTER_CONFIRMATION = "send_command_after_confirmation"
    SEND_COMMAND_IMMEDIATELY = "send_command_immediately"

class PrinterCommand(Enum):
    PAUSE = "pause"
    STOP = "stop"
    NONE = "none"

class NotificationType(Enum):
    EMAIL = "email"

    #todo
    DISCORD = "discord"

notification_type = NotificationType.EMAIL
printer_command_when_failure_detected = PrinterCommand.PAUSE
printer_command_response_not_received = PrinterCommand.NONE
printer_command_failed_to_send_alert = PrinterCommand.PAUSE

action_when_failure_detected = FailureAction.SEND_COMMAND_AFTER_CONFIRMATION

CONFIRMATION_RETRY_AMOUNT = 20
PRINTER_ONLINE_CHECK_INTERVAL = 10
PROCESS_ONE_FRAME_INTERVAL = 1
