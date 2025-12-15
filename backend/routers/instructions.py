from fastapi import Depends, HTTPException, APIRouter
from sqlalchemy.orm import Session
from typing import List
import models
import schemas
from database import get_db

router = APIRouter(prefix="/instructions", tags=["instructions"])

@router.post("/", response_model=schemas.Instruction)
def create_instruction(instruction: schemas.InstructionCreate, db: Session = Depends(get_db)):
    # Verify user exists
    recipe = db.query(models.Recipe).filter(models.Recipe.id == instruction.recipe_id).first()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    db_instruction = models.Instruction(**instruction.dict())
    db.add(db_instruction)
    db.commit()
    db.refresh(db_instruction)
    return db_instruction

@router.get("/", response_model=List[schemas.Instruction])
def get_instructions(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    users = db.query(models.Instruction).offset(skip).limit(limit).all()
    return users

@router.get("/recipe/{recipe_id}", response_model=List[schemas.Instruction])
def get_instructions_from_recipe(recipe_id: int, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    instructions = db.query(models.Instruction).filter(models.Instruction.recipe_id == recipe_id).offset(skip).limit(limit).all()
    return instructions

@router.get("/{instruction_id}", response_model=schemas.Instruction)
def get_instruction(instruction_id: int, db: Session = Depends(get_db)):
    instruction = db.query(models.Instruction).filter(models.Instruction.id == instruction_id).first()
    if instruction is None:
        raise HTTPException(status_code=404, detail="Instruction not found")
    return instruction

@router.put("/{instruction_id}", response_model=schemas.Instruction)
def update_instruction(instruction_id: int, instruction: schemas.InstructionUpdate, db: Session = Depends(get_db)):
    db_instruction = db.query(models.Instruction).filter(models.Instruction.id == instruction_id).first()
    if db_instruction is None:
        raise HTTPException(status_code=404, detail="Instruction not found")
    for field, value in instruction.dict(exclude_unset=True).items():
        setattr(db_instruction, field, value)
    db.commit()
    db.refresh(db_instruction)
    return db_instruction

@router.delete("/{instruction_id}")
def delete_instruction(instruction_id: int, db: Session = Depends(get_db)):
    instruction = db.query(models.Instruction).filter(models.Instruction.id == instruction_id).first()
    if instruction is None:
        raise HTTPException(status_code=404, detail="Instruction not found")
    db.delete(instruction)
    db.commit()
    return {"message": "Instruction deleted successfully"}