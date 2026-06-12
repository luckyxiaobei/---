"""数据采集器基类"""
from abc import ABC, abstractmethod
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from app.config import settings


class BaseCollector(ABC):
    """所有数据采集器的基类"""

    def __init__(self):
        self.name = self.__class__.__name__

    @abstractmethod
    def collect(self, *args, **kwargs) -> List[Dict[str, Any]]:
        """执行数据采集，返回数据记录列表"""
        ...

    def transform(self, raw: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """数据清洗和转换，子类可覆盖"""
        return raw

    def validate(self, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """数据验证，过滤无效数据"""
        valid = []
        for r in records:
            if all(v is not None for v in r.values()):
                valid.append(r)
        return valid

    def run(self, *args, **kwargs) -> List[Dict[str, Any]]:
        """完整的采集流水线"""
        raw = self.collect(*args, **kwargs)
        transformed = self.transform(raw)
        validated = self.validate(transformed)
        return validated
