from app.repositories.request_repository import RequestRepository
from app.core.transaction import transactional
from app.core.exceptions import EntityNotFoundError

class RequestService:
    def __init__(self, request_repo: RequestRepository = None):
        self._req_repo = request_repo or RequestRepository()

    def get_by_id(self, request_id: int):
        req = self._req_repo.find_by_id(request_id)
        if not req:
            raise EntityNotFoundError("Request not found")
        return req

    @transactional
    def update_cp_review(self, request_id: int, stage: str, data: dict):
        req = self.get_by_id(request_id)
        
        # stage can be cp_minus1, cp0, cp1, cp2, cp3
        # update relevant fields
        if f"{stage}_result" in data:
            setattr(req, f"{stage}_result", data[f"{stage}_result"])
        if f"{stage}_notes" in data:
            setattr(req, f"{stage}_notes", data[f"{stage}_notes"])
        if f"{stage}_reviewer" in data:
            setattr(req, f"{stage}_reviewer", data[f"{stage}_reviewer"])
        if f"{stage}_date" in data:
            setattr(req, f"{stage}_date", data[f"{stage}_date"])
            
        return req
    
    @transactional
    def delete_request(self, request_id: int):
        return self._req_repo.delete(request_id)

    @transactional
    def create_request(self, data: dict):
        return self._req_repo.create(**data)
