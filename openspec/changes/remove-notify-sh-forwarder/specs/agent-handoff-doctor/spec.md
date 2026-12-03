## REMOVED Requirements

### Requirement: Doctor points out a notifier without handoff events
**Reason**: The handoff hook no longer selects a shell notification hook (Work Item D-010), so there is no older hook to warn about.
**Migration**: A machine without `telegram-notify.py` gets the existing `warn notify` line saying notices will not be delivered, which points to `/notify-setup`.
