from bot.tools import search, linkedin, google_calendar, gmail, document_processor

ALL_TOOLS = [
    search.TOOL_DEFINITION,
    linkedin.TOOL_DEFINITION,
    google_calendar.CREATE_EVENT_TOOL,
    google_calendar.LIST_EVENTS_TOOL,
    gmail.TOOL_DEFINITION,
    document_processor.EXTRACT_PDF_TOOL,
    document_processor.EXTRACT_EXCEL_TOOL,
    document_processor.WRITE_TO_EXCEL_TOOL,
    document_processor.GET_EXCEL_STATUS_TOOL,
]

TOOL_HANDLERS = {
    "web_search": lambda args: search.web_search(**args),
    "create_linkedin_post": lambda args: linkedin.create_linkedin_post(**args),
    "create_calendar_event": lambda args: google_calendar.create_event(**args),
    "list_calendar_events": lambda args: google_calendar.list_events(**args),
    "send_email": lambda args: gmail.send_email(**args),
    "extract_pdf": lambda args: document_processor.extract_pdf(**args),
    "extract_excel": lambda args: document_processor.extract_excel(**args),
    "write_to_excel": lambda args: document_processor.write_to_excel(**args),
    "get_excel_status": lambda args: document_processor.get_excel_status(),
}
