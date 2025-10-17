from aiogram.fsm.state import State, StatesGroup

class BroadcastStates(StatesGroup):
    receive_text = State()
    receive_button_data = State()
    receive_photo = State()
    add_button = State()
    
class top_up(StatesGroup):
    stars = State()

class withdraw(StatesGroup):
    stars_withdraw = State()
    
class admin_states(StatesGroup):
    user_id = State()
    logs_chat_id = State()
    robber_id = State()
    days = State()
    amount = State()