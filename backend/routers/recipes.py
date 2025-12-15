from fastapi import Depends, HTTPException, APIRouter, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
import models
import schemas
from database import get_db
from upload_utils import delete_file, save_upload_file

router = APIRouter(prefix="/recipes", tags=["recipes"])

@router.post("/", response_model=schemas.Recipe)
async def create_recipe(
    name: str = Form(...),
    cooking_time: int = Form(...),
    difficulty: schemas.Difficulty = Form(...),
    servings: int = Form(1),
    book_id: int = Form(...),
    ingredients: list = Form([]),  # JSON string of ingredients
    instructions: list = Form([]),  # JSON string of ingredients
    image: Optional[str] = File(None),
    db: Session = Depends(get_db)
):
    """Create recipe with optional image upload"""
    # Verify book exists
    book = db.query(models.Book).filter(models.Book.id == book_id).first()
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    # Create recipe
    recipe_data = {
        "name": name,
        "instructions": instructions,
        "cooking_time": cooking_time,
        "difficulty": difficulty,
        "servings": servings,
        "book_id": book_id
    }
    db_recipe = models.Recipe(**recipe_data)
    db.add(db_recipe)
    db.commit()
    db.refresh(db_recipe)
    # Handle image upload
    if image:
        image_path = await save_upload_file(image, "recipes")
        db_recipe.image = image_path
        db.commit()
    # Add ingredients (parse JSON string)
    import json
    try:
        ingredient_list = json.loads(ingredients)
        for ingredient_data in ingredient_list:
            ingredient = db.query(models.Ingredient).filter(
                models.Ingredient.id == ingredient_data['ingredient_id']
            ).first()
            if ingredient is None:
                raise HTTPException(status_code=404, detail=f"Ingredient {ingredient_data['ingredient_id']} not found")
            
            stmt = models.recipe_ingredient.insert().values(
                recipe_id=db_recipe.id,
                ingredient_id=ingredient_data['ingredient_id'],
                quantity=ingredient_data['quantity'],
                unit=ingredient_data['unit']
            )
            db.execute(stmt)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid ingredients format")
    db.commit()
    db.refresh(db_recipe)
    return db_recipe

@router.get("/", response_model=List[schemas.Recipe])
def get_recipes(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    recipes = db.query(models.Recipe).offset(skip).limit(limit).all()
    return recipes

@router.get("/{recipe_id}", response_model=schemas.Recipe)
def get_recipe(recipe_id: int, db: Session = Depends(get_db)):
    recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return recipe

@router.put("/{recipe_id}", response_model=schemas.Recipe)
def update_recipe(recipe_id: int, recipe: schemas.RecipeUpdate, db: Session = Depends(get_db)):
    db_recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if db_recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    # Update basic fields
    for field, value in recipe.dict(exclude={'ingredients'}).items():
        setattr(db_recipe, field, value)
    # Update ingredients (clear and re-add)
    db.execute(
        models.recipe_ingredient.delete().where(
            models.recipe_ingredient.c.recipe_id == recipe_id
        )
    )
    for ingredient_data in recipe.ingredients:
        # Verify ingredient exists
        ingredient = db.query(models.Ingredient).filter(
            models.Ingredient.id == ingredient_data.ingredient_id
        ).first()
        if ingredient is None:
            raise HTTPException(status_code=404, detail=f"Ingredient {ingredient_data.ingredient_id} not found")
        # Add to association table
        stmt = models.recipe_ingredient.insert().values(
            recipe_id=recipe_id,
            ingredient_id=ingredient_data.ingredient_id,
            quantity=ingredient_data.quantity,
            unit=ingredient_data.unit
        )
        db.execute(stmt)
    db.commit()
    db.refresh(db_recipe)
    return db_recipe

@router.delete("/{recipe_id}")
def delete_recipe(recipe_id: int, db: Session = Depends(get_db)):
    recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    db.delete(recipe)
    db.commit()
    return {"message": "Recipe deleted successfully"}

@router.post("/upload/{recipe_id}")
async def upload_recipe_image(
    recipe_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload image for a recipe"""
    recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    # Delete old image if exists
    if recipe.image:
        await delete_file(recipe.image)
    # Save new image
    image_path = await save_upload_file(file, "recipes")
    recipe.image = image_path
    db.commit()
    return {"image_path": image_path}

@router.delete("/images/{recipe_id}")
async def delete_recipe_image(recipe_id: int, db: Session = Depends(get_db)):
    """Delete recipe image"""
    recipe = db.query(models.Recipe).filter(models.Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if recipe.image:
        await delete_file(recipe.image)
        recipe.image = None
        db.commit()
    return {"message": "Image deleted successfully"}