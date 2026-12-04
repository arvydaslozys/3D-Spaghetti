from enum import Enum

class FailureAction(Enum):
    ONLY_SEND_NOTIFICATION = "only_send_notification"
    SEND_COMMAND_AFTER_CONFIRMATION = "send_command_after_confirmation"
    SEND_COMMAND_IMMEDIATELY = "send_command_immediately"

class PrinterCommand(Enum):
    PAUSE = "pause"
    STOP = "stop"

class NotificationType(Enum):
    EMAIL = "email"

    #todo
    DISCORD = "discord"

notifcation_type = NotificationType.EMAIL
printer_command_when_failure_detected = PrinterCommand.PAUSE
action_when_failure_detected = FailureAction.SEND_COMMAND_AFTER_CONFIRMATION

PRINTER_ONLINE_CHECK_INTERVAL = 10
PROCESS_ONE_FRAME_INTERVAL = 1
