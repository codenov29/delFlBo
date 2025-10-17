import os

def get_admins():
    
    str_admins = os.getenv('ADMINS').split(', ')
    int_admins = list()
    
    for i in str_admins:
        int_admins.append(int(i))
        
    return int_admins