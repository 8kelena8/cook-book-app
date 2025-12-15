from sqlalchemy import Column, Integer, String, Text, Float, ForeignKey, Table, Date, Boolean, DateTime
from sqlalchemy.orm import relationship
from database import Base
import datetime

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(100), nullable=True) 
    last_name = Column(String(100), nullable=True) 
    middle_name = Column(String(100), nullable=True) 
    gender = Column(String(100), nullable=True) 
    dob = Column(Date, nullable=True) 
    country = Column(String(100), nullable=True) 
    city = Column(String(100), nullable=True) 
    user_name = Column(String(50), unique=True)
    email = Column(String(100), unique=True, index=True)
    password = Column(String(100), nullable=True) 
    profile_picture = Column(String(255), nullable=True)  

    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    books = relationship("Book", back_populates="owner")

class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), index=True)
    description = Column(Text, nullable=True)
    cover_image = Column(String(255), nullable=True)  
    user_id = Column(Integer, ForeignKey("users.id"))

    owner = relationship("User", back_populates="books")
    recipes = relationship("Recipe", back_populates="book")

recipe_ingredient = Table(
    'recipe_ingredient',
    Base.metadata,
    Column('recipe_id', Integer, ForeignKey('recipes.id'), primary_key=True),
    Column('ingredient_id', Integer, ForeignKey('ingredients.id'), primary_key=True),
    Column('quantity', Float, nullable=False),
    Column('unit_type', String(50), nullable=False)
)

class Recipe(Base):
    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), index=True)
    cooking_time = Column(Integer)
    difficulty = Column(String(20))
    servings = Column(Integer, default=1)
    image = Column(String(255), nullable=True)  
    book_id = Column(Integer, ForeignKey("books.id"))

    book = relationship("Book", back_populates="recipes")
    ingredients = relationship("Ingredient", secondary=recipe_ingredient, back_populates="recipes")
    instructions = relationship("Instruction", back_populates="recipes")

class Ingredient(Base):
    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), index=True)
    description = Column(String(100), nullable=True)
    image = Column(String(255), nullable=True)  

    recipes = relationship("Recipe", secondary=recipe_ingredient, back_populates="ingredients")

class Instruction(Base):
    __tablename__ = "instructions"

    id = Column(Integer, primary_key=True, index=True)
    order = Column(Integer)
    description = Column(Text)
    recipe_id = Column(Integer, ForeignKey("recipes.id"))

    recipes = relationship("Recipe", back_populates="instructions")

class ShopingList(Base):
    __tablename__ = "shoping_lists"

    id = Column(Integer, primary_key=True, index=True)
    ingredient_id = Column(Integer, ForeignKey("ingredients.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    quantity = Column('quantity', Float, nullable=False)
    unit_type = Column('unit_type', String(50), nullable=False)
    checked = Column('checked', Boolean, nullable=False)
    
    ingredients = relationship("Ingredient")
    owner = relationship("User")