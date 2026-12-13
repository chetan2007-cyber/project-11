TASK_EXTRACTION_GUIDANCE = """
Extract only explicit action items committed during the meeting.
Each draft_task must have: title, description, assignee_id (UUID or null), collaborator_ids, deadline (ISO-8601 or null), priority (LOW|MEDIUM|HIGH|URGENT), estimated_duration (minutes), dependencies (list of prerequisite task titles), confidence (0.0-1.0), source_segment_ids.
"""
