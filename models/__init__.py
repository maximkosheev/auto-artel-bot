from pydantic import BaseModel


class LoggerableModel(BaseModel):
    def get_log_str(self):
        pass
