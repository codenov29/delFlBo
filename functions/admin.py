from aiogram.filters import BaseFilter
from aiogram.types import Message, CallbackQuery
from typing import List, Union, Tuple

class IsAdminMessage(BaseFilter):
    
    def __init__(self, user_ids: Union[int, List[int], Tuple[int]]) -> None:
        self.user_ids = user_ids
        
    async def __call__(self, message: Message) -> bool:
        if isinstance(self.user_ids, int):
            return message.from_user.id == self.user_ids
        return message.from_user.id in self.user_ids

class IsAdminCallbackQuery(BaseFilter):
    
    def __init__(self, user_ids: Union[int, List[int], Tuple[int]]) -> None:
        self.user_ids = user_ids
        
    async def __call__(self, callback: CallbackQuery) -> bool:
        if isinstance(self.user_ids, int):
            return callback.from_user.id == self.user_ids
        return callback.from_user.id in self.user_ids