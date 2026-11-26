from abc import ABC, abstractmethod

class BaseJobProvider(ABC):
    @abstractmethod
    def get_provider_name(self) -> str:
        """Returns the human-readable name of the job provider."""
        pass

    @abstractmethod
    def fetch_jobs(self, query=None, category=None, location=None, limit=50) -> list:
        """
        Fetches job records matching the query parameters.
        Returns a list of dicts formatted to match the Job model schema.
        """
        pass
