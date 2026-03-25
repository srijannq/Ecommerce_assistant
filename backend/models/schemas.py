from pydantic import BaseModel

class ChatRequest(BaseModel):
    user_id: str
    message: str

class OrderRequest(BaseModel):
    order_id: str

class ReturnRequest(BaseModel):
    order_date: str
    category: str

class ShippingRequest(BaseModel):
    tracking_number: str
