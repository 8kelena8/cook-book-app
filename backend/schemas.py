from pydantic import BaseModel, EmailStr, SecretStr, field_validator, Field
from typing import List, Optional
from enum import Enum
from datetime import date, datetime

class Unit(str, Enum):
    mg = "mg"
    g = "g"
    kg = "kg"
    lb = "lb"
    oz = "oz"
    cup = "cup"
    ml = "ml"
    l = "l"
    tsp = "tsp"
    tbsp = "tbsp"
    unit = "unit"

class Difficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"
    veryhard = "very hard"

# ==================== INSTRUCTIONS ====================
class InstructionBase(BaseModel):
    order: int
    description: str | None = None

class InstructionCreate(InstructionBase):
    recipe_id: int

class InstructionUpdate(InstructionBase):
    pass

class Instruction(InstructionBase):
    id: int
    recipe_id: int

    class Config:
        from_attributes = True

# ==================== INGREDIENTS ====================
class IngredientBase(BaseModel):
    name: str
    description: str | None = None
    image: str | None = None

class IngredientCreate(IngredientBase):
    pass

class IngredientUpdate(IngredientBase):
    pass

class Ingredient(IngredientBase):
    id: int

    class Config:
        from_attributes = True

# ==================== RECIPE INGREDIENTS ====================
class RecipeIngredientBase(BaseModel):
    quantity: float
    unit_type: Unit
    ingredient_id: int

class RecipeIngredientCreate(RecipeIngredientBase):
    recipe_id: int

class RecipeIngredientUpdate(RecipeIngredientBase):
    pass

class RecipeIngredient(RecipeIngredientBase):
    ingredient: Ingredient

    class Config:
        from_attributes = True

# ==================== RECIPES ====================
class RecipeBase(BaseModel):
    name: str
    cooking_time: int = 0
    difficulty: Difficulty | None = None
    servings: int = 1
    image: str | None = None

class RecipeCreate(RecipeBase):
    book_id: int

class RecipeUpdate(RecipeBase):
    pass

class Recipe(RecipeBase):
    id: int
    book_id: int
    ingredients: List[RecipeIngredient] = []
    instructions: List[Instruction] = []

    class Config:
        from_attributes = True

# ==================== BOOKS ====================
class BookBase(BaseModel):
    title: str = "First Book"
    description: str | None = None
    cover_image: str | None = None

class BookCreate(BookBase):
    user_id: int

class BookUpdate(BookBase):
    pass

class Book(BookBase):
    id: int
    user_id: int
    recipes: List[Recipe] = []

    class Config:
        from_attributes = True

# ==================== SHOPPING LISTS ====================
class ShoppingListBase(BaseModel):
    quantity: int = 1
    unit_type: Unit | None = None
    checked: bool = False

class ShoppingListCreate(ShoppingListBase):
    ingredient_id: int
    user_id: int

class ShoppingListUpdate(ShoppingListBase):
    pass

class ShoppingList(ShoppingListBase):
    id: int
    ingredient_id: int
    user_id: int
    ingredient: Ingredient | None = None

    class Config:
        from_attributes = True


# ==================== TOKENS ====================
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    user_id: Optional[int] = None
    username: Optional[str] = None


# ==================== USERS ====================
class UserLogin(BaseModel):
    username: str
    password: str

class UserRegister(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    confirm_password: str

class UserBase(BaseModel):
    email: EmailStr
    profile_picture: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    middle_name: Optional[str] = None
    gender: Optional[str] = None
    dob: Optional[date] = None
    country: Optional[str] = None
    city: Optional[str] = None
    user_name: Optional[str] = None
    is_active: bool = True
    is_admin: bool = False

class UserInDB(UserBase):
    hashed_password: str
    is_active: bool = True
    is_admin: bool = False
    created_at: datetime
    last_login: Optional[datetime] = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)

    # @field_validator('password')
    # @classmethod
    # def validate_password(cls, v: str):
    #     if len(v) < 8:
    #         raise ValueError('Password must be at least 8 characters')
    #     if not any(char.isdigit() for char in v):
    #         raise ValueError('Password must contain at least one number')
    #     if not any(char.isalpha() for char in v):
    #         raise ValueError('Password must contain at least one letter')
    #     return v   

class UserUpdate(UserBase):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    middle_name: Optional[str] = None
    gender: Optional[str] = None
    dob: Optional[date] = None
    country: Optional[str] = None
    city: Optional[str] = None
    email: Optional[EmailStr] = None
    profile_picture: Optional[str] = None
    password: Optional[str] = None

class User(UserBase):
    id: int
    books: List[Book] = []
    shopping_list: List[ShoppingList] = []
    created_at: datetime
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True


# ==================== TOKENS ====================
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: Optional[int] = None
    email: Optional[str] = None
    user_name: Optional[str] = None