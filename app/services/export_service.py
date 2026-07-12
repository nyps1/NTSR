from io import BytesIO
from app.utils.export_excel import export_requests_to_excel
from app.utils.import_excel import import_excel_file
from app.repositories.request_repository import RequestRepository

class ExportService:
    def __init__(self, request_repo: RequestRepository = None):
        self._req_repo = request_repo or RequestRepository()

    def export_all(self):
        # Could take filter queries here if needed
        query = self._req_repo.find_all()
        # the export_requests_to_excel function currently takes a query or list
        return export_requests_to_excel(query)

    def export_by_query(self, query):
        return export_requests_to_excel(query.all())

    def import_excel(self, file_stream, sheet_name=None, update_existing=True, dry_run=False):
        return import_excel_file(
            file_stream, 
            sheet_name=sheet_name, 
            update_existing=update_existing, 
            dry_run=dry_run
        )
