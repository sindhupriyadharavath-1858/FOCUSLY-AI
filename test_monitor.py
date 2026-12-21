
from modules.activity_monitor import get_activity_status

status = get_activity_status()

print("\nFOCUSLY AI - Activity Monitor Test")
print("----------------------------------")

print("Windows supported:", status["supported"])
print("Active application:", status["process"])
print("System idle time:", status["idle_seconds"], "seconds")