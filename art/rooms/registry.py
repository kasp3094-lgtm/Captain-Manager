"""Rooms by id: each function in rooms/deck*.py builds one, furnished and ready to be lit."""
ROOMS: dict = {}


def room(room_id: str):
    def wrap(fn):
        ROOMS[room_id] = fn
        return fn

    return wrap
