#(©)CodeXBotz
#recoded by its_tartaglia_Childe
#Modified: Added group tracking for broadcast

import asyncio
import pymongo, os
from config import DB_URI, DB_NAME


dbclient = pymongo.MongoClient(DB_URI)
database = dbclient[DB_NAME]


user_data = database['users']
admin_data = database['admins']
group_data = database['groups']  # NEW: Collection untuk tracking group

# ====== USER FUNCTIONS ======

async def present_user(user_id: int):
    loop = asyncio.get_running_loop()
    found = await loop.run_in_executor(None, lambda: user_data.find_one({'_id': user_id}))
    return bool(found)

async def add_user(user_id: int):
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, lambda: user_data.insert_one({'_id': user_id}))
    return

async def full_userbase():
    loop = asyncio.get_running_loop()
    user_docs = await loop.run_in_executor(None, lambda: list(user_data.find()))
    return [doc['_id'] for doc in user_docs]

async def del_user(user_id: int):
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, lambda: user_data.delete_one({'_id': user_id}))
    return

# ====== GROUP FUNCTIONS (NEW) ======

async def present_group(group_id: int):
    loop = asyncio.get_running_loop()
    found = await loop.run_in_executor(None, lambda: group_data.find_one({'_id': group_id}))
    return bool(found)

async def add_group(group_id: int, title: str = ""):
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, lambda: group_data.update_one(
        {'_id': group_id},
        {'$set': {'_id': group_id, 'title': title}},
        upsert=True
    ))
    return

async def full_groupbase():
    loop = asyncio.get_running_loop()
    group_docs = await loop.run_in_executor(None, lambda: list(group_data.find()))
    return [doc['_id'] for doc in group_docs]

async def del_group(group_id: int):
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, lambda: group_data.delete_one({'_id': group_id}))
    return

async def count_groups():
    loop = asyncio.get_running_loop()
    count = await loop.run_in_executor(None, lambda: group_data.count_documents({}))
    return count

# ====== ADMIN FUNCTIONS ======

async def present_admin(admin_id: int):
    loop = asyncio.get_running_loop()
    found = await loop.run_in_executor(None, lambda: admin_data.find_one({'_id': admin_id}))
    return bool(found)

async def add_admin(admin_id: int):
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, lambda: admin_data.insert_one({'_id': admin_id}))
    return

async def full_adminbase():
    loop = asyncio.get_running_loop()
    admin_docs = await loop.run_in_executor(None, lambda: list(admin_data.find()))
    return [doc['_id'] for doc in admin_docs]

async def del_admin(admin_id: int):
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(None, lambda: admin_data.delete_one({'_id': admin_id}))
    return

async def full_groupbase_details():
    loop = asyncio.get_running_loop()
    group_docs = await loop.run_in_executor(None, lambda: list(group_data.find()))
    return [{'id': doc['_id'], 'title': doc.get('title', 'Unknown')} for doc in group_docs]
