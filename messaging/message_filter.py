import os
import importlib.util
from abc import ABC, abstractmethod
from typing import List, Dict, Any
import re


class MessageFilter(ABC):
    @abstractmethod
    def filter(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        pass
    
    @abstractmethod
    def get_name(self) -> str:
        pass
    
    @abstractmethod
    def get_description(self) -> str:
        pass


class FilterManager:
    def __init__(self, filters_directory: str = None):
        if filters_directory is None:
            filters_directory = os.path.join(os.path.dirname(__file__), 'filters')
        self.filters_directory = filters_directory
        self.filters = []
        self.load_filters()
    
    def load_filters(self):
        if not os.path.exists(self.filters_directory):
            os.makedirs(self.filters_directory)
            return
        
        filter_files = []
        for filename in os.listdir(self.filters_directory):
            if filename.endswith('_filter.py') and not filename.startswith('__'):
                match = re.match(r'^(\d+)_.*\.py$', filename)
                if match:
                    order = int(match.group(1))
                    filter_files.append((order, filename))
        
        filter_files.sort(key=lambda x: x[0])
        
        for _, filename in filter_files:
            filepath = os.path.join(self.filters_directory, filename)
            self._load_filter_from_file(filepath)
    
    def _load_filter_from_file(self, filepath: str):
        module_name = os.path.splitext(os.path.basename(filepath))[0]
        
        spec = importlib.util.spec_from_file_location(module_name, filepath)
        if spec is None or spec.loader is None:
            return
        
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        for attr_name in dir(module):
            attr = getattr(module, attr_name)
            if (isinstance(attr, type) and 
                issubclass(attr, MessageFilter) and 
                attr != MessageFilter):
                try:
                    filter_instance = attr()
                    self.filters.append(filter_instance)
                except:
                    pass
    
    def apply_filters(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        filtered_messages = messages.copy()
        
        for filter_obj in self.filters:
            filtered_messages = filter_obj.filter(filtered_messages)
        
        return filtered_messages
    
    def add_filter(self, filter_instance: MessageFilter):
        if isinstance(filter_instance, MessageFilter):
            self.filters.append(filter_instance)
    
    def remove_filter(self, filter_name: str):
        self.filters = [f for f in self.filters if f.get_name() != filter_name]
    
    def list_filters(self) -> List[Dict[str, str]]:
        return [
            {
                "name": f.get_name(),
                "description": f.get_description()
            }
            for f in self.filters
        ]
    
    def clear_filters(self):
        self.filters = []
    
    def reload_filters(self):
        self.filters = []
        self.load_filters()