from fastapi import Depends, HTTPException, APIRouter, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
import models
import schemas
from database import get_db
from upload_utils import delete_file, save_upload_file

router = APIRouter(prefix="/ingredients", tags=["ingredients"])


@router.post("/", response_model=schemas.Ingredient)
async def create_ingredient(
    name: str = Form(...),
    description: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):

    existing_ingredient = db.query(models.Ingredient).filter(models.Ingredient.name.ilike(name)).first()
    
    if existing_ingredient:
        raise HTTPException(status_code=400, detail=f"Ingredient '{name}' already exists")
    
    db_ingredient = models.Ingredient(
        name=name,
        description=description
    )
    db.add(db_ingredient)
    db.commit()
    db.refresh(db_ingredient)
    
    if image:
        try:
            image_path = await save_upload_file(image, "ingredients")
            db_ingredient.image = image_path
            db.commit()
            db.refresh(db_ingredient)
        except Exception as e:
            print(f"Failed to upload image for ingredient {db_ingredient.id}: {e}")
    
    return db_ingredient


@router.get("/", response_model=List[schemas.Ingredient])
def get_ingredients(
    skip: int = 0, 
    limit: int = 100, 
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):

    query = db.query(models.Ingredient)
    if search:
        query = query.filter(models.Ingredient.name.ilike(f"%{search}%"))
    ingredients = query.offset(skip).limit(limit).all()
    return ingredients


@router.get("/{ingredient_id}", response_model=schemas.Ingredient)
def get_ingredient(ingredient_id: int, db: Session = Depends(get_db)):

    ingredient = db.query(models.Ingredient).filter(models.Ingredient.id == ingredient_id).first()
    if ingredient is None:
        raise HTTPException(status_code=404, detail="Ingredient not found")
    return ingredient


@router.put("/{ingredient_id}", response_model=schemas.Ingredient)
async def update_ingredient(
    ingredient_id: int,
    name: Optional[str] = None,
    description: Optional[str] = None,
    db: Session = Depends(get_db)
):
    
    db_ingredient = db.query(models.Ingredient).filter(models.Ingredient.id == ingredient_id).first()
    
    if db_ingredient is None:
        raise HTTPException(status_code=404, detail="Ingredient not found")
    
    if name is not None:
        existing = db.query(models.Ingredient).filter(models.Ingredient.name.ilike(name), 
                                                      models.Ingredient.id != ingredient_id).first()
        
        if existing:
            raise HTTPException(status_code=400, detail=f"Ingredient with name '{name}' already exists")
        db_ingredient.name = name
    
    if description is not None:
        db_ingredient.description = description
    
    db.commit()
    db.refresh(db_ingredient)
    return db_ingredient


@router.post("/{ingredient_id}/image", response_model=schemas.Ingredient)
async def update_ingredient_image(
    ingredient_id: int,
    image: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    
    db_ingredient = db.query(models.Ingredient).filter(models.Ingredient.id == ingredient_id).first()
    
    if not db_ingredient:
        raise HTTPException(status_code=404, detail="Ingredient not found")
    
    try:
        if db_ingredient.image:
            await delete_file(db_ingredient.image)

        image_path = await save_upload_file(image, "ingredients")
        db_ingredient.image = image_path
        db.commit()
        db.refresh(db_ingredient)
        return db_ingredient
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to update image: {str(e)}")


@router.delete("/{ingredient_id}/image", response_model=schemas.Ingredient)
async def remove_ingredient_image(ingredient_id: int, db: Session = Depends(get_db)):

    db_ingredient = db.query(models.Ingredient).filter(models.Ingredient.id == ingredient_id).first()
    
    if not db_ingredient:
        raise HTTPException(status_code=404, detail="Ingredient not found")
    
    if not db_ingredient.image:
        raise HTTPException(status_code=400, detail="Ingredient has no image")
    
    try:
        await delete_file(db_ingredient.image)
        db_ingredient.image = None
        db.commit()
        db.refresh(db_ingredient)
        return db_ingredient
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to remove image: {str(e)}")


@router.delete("/{ingredient_id}")
async def delete_ingredient(ingredient_id: int, db: Session = Depends(get_db)):

    ingredient = db.query(models.Ingredient).filter(models.Ingredient.id == ingredient_id).first()
    if ingredient is None:
        raise HTTPException(status_code=404, detail="Ingredient not found")
    try:
        await delete_file(ingredient.image)
        ingredient.image = None
        db.commit()
        db.refresh(ingredient)
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to remove image: {str(e)}")
    
    finally:
        db.delete(ingredient)
        db.commit()
        return {"message": "Ingredient deleted successfully"}