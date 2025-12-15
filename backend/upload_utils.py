from fastapi import HTTPException, UploadFile
import uuid
from pathlib import Path
import imghdr  # Para verificación real del tipo de imagen
import os
from dotenv import load_dotenv

load_dotenv()

MAX_FILE_SIZE = os.getenv("MAX_FILE_SIZE")
ALLOWED_EXTENSIONS = os.getenv("ALLOWED_EXTENSIONS")
ALLOWED_IMAGE_TYPES = os.getenv("ALLOWED_IMAGE_TYPES")

# Directorios de subida - configurado para seguridad
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
(UPLOAD_DIR / "recipes").mkdir(exist_ok=True)
(UPLOAD_DIR / "ingredients").mkdir(exist_ok=True)
(UPLOAD_DIR / "books").mkdir(exist_ok=True)
(UPLOAD_DIR / "users").mkdir(exist_ok=True)

# Configuración de seguridad
# ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
# ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
# MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

def validate_filename(filename: str) -> bool:
    """Validar que el nombre del archivo sea seguro"""
    # Evitar path traversal attacks
    if ".." in filename or "/" in filename or "\\" in filename:
        return False
    
    # Verificar extensión
    _, ext = os.path.splitext(filename)
    return ext.lower() in ALLOWED_EXTENSIONS

def get_file_extension(content_type: str) -> str:
    """Obtener extensión basada en content-type"""
    mapping = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/gif": ".gif",
        "image/webp": ".webp"
    }
    return mapping.get(content_type, ".jpg")

async def save_upload_file(upload_file: UploadFile, subdirectory: str) -> str:
    """Save uploaded file and return the file path with security validations"""
    
    # 1. Validar tipo de contenido
    if upload_file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400, 
            detail=f"File type '{upload_file.content_type}' not allowed. Allowed types: {', '.join(ALLOWED_IMAGE_TYPES)}"
        )
    
    # 2. Validar nombre del archivo
    if not upload_file.filename or not validate_filename(upload_file.filename):
        raise HTTPException(
            status_code=400,
            detail="Invalid filename"
        )
    
    # 3. Leer contenido con límite de tamaño
    try:
        contents = await upload_file.read(MAX_FILE_SIZE + 1)
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Error reading file: {str(e)}"
        )
    
    # 4. Verificar tamaño
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400, 
            detail=f"File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB"
        )
    
    # 5. Verificación adicional del tipo de imagen
    image_type = imghdr.what(None, h=contents)
    if not image_type or image_type not in ["jpeg", "png", "gif", "webp"]:
        raise HTTPException(
            status_code=400,
            detail=f"File is not a valid image. Detected type: {image_type}"
        )
    
    # 6. Generar nombre único seguro
    file_extension = get_file_extension(upload_file.content_type)
    filename = f"{uuid.uuid4()}{file_extension}"
    file_path = UPLOAD_DIR / subdirectory / filename
    
    try:
        # 7. Guardar archivo
        with open(file_path, "wb") as f:
            f.write(contents)
        
        # 8. Verificar que el archivo se guardó correctamente
        if not file_path.exists() or file_path.stat().st_size == 0:
            raise HTTPException(
                status_code=500,
                detail="Failed to save file"
            )
        
        # 9. Establecer permisos seguros (solo lectura para otros)
        file_path.chmod(0o644)
        
        # 10. Retornar ruta relativa
        return f"/uploads/{subdirectory}/{filename}"
        
    except PermissionError:
        raise HTTPException(
            status_code=500,
            detail="Permission denied when saving file"
        )
    except Exception as e:
        # Si hay error, limpiar archivo parcial
        if file_path.exists():
            try:
                file_path.unlink()
            except:
                pass
        raise HTTPException(
            status_code=500,
            detail=f"Error saving file: {str(e)}"
        )

async def delete_file(file_path: str) -> bool:
    """Delete file from filesystem safely"""
    if not file_path:
        return False
    
    try:
        # Convertir ruta URL a ruta de sistema de archivos
        if file_path.startswith("/uploads/"):
            relative_path = file_path.replace("/uploads/", "")
            actual_path = UPLOAD_DIR / relative_path
        elif file_path.startswith("http://") or file_path.startswith("https://"):
            # Si es una URL completa, extraer la parte del archivo
            # Asumiendo estructura: http://localhost:8000/uploads/...
            parts = file_path.split("/uploads/")
            if len(parts) > 1:
                actual_path = UPLOAD_DIR / parts[1]
            else:
                return False
        else:
            # Asumir que ya es una ruta relativa
            actual_path = UPLOAD_DIR / file_path
        
        # Verificar que el archivo existe y está en el directorio permitido
        if not actual_path.exists():
            return False
        
        # Verificar seguridad: asegurar que el archivo está dentro de UPLOAD_DIR
        try:
            actual_path.relative_to(UPLOAD_DIR)
        except ValueError:
            # El archivo está fuera del directorio permitido - posible ataque
            return False
        
        # Eliminar archivo
        actual_path.unlink()
        return True
        
    except Exception as e:
        print(f"Error deleting file {file_path}: {e}")
        return False

def get_image_url(image_path: str, base_url: str = "http://localhost:8000") -> str:
    """Get full URL for an image"""
    if not image_path:
        return ""
    
    # Si ya es una URL completa, devolverla
    if image_path.startswith("http://") or image_path.startswith("https://"):
        return image_path
    
    # Si es una ruta relativa, construir URL completa
    if not image_path.startswith("/"):
        image_path = f"/{image_path}"
    
    # Asegurar que comience con /uploads
    if not image_path.startswith("/uploads/"):
        image_path = f"/uploads{image_path}"
    
    return f"{base_url}{image_path}"

def cleanup_old_files(directory: str, max_age_days: int = 30):
    """Clean up old files from a directory (opcional, para mantenimiento)"""
    import time
    dir_path = UPLOAD_DIR / directory
    
    if not dir_path.exists():
        return
    
    current_time = time.time()
    cutoff_time = current_time - (max_age_days * 24 * 60 * 60)
    
    for file_path in dir_path.iterdir():
        if file_path.is_file():
            file_age = file_path.stat().st_mtime
            if file_age < cutoff_time:
                try:
                    file_path.unlink()
                except:
                    pass

def validate_image_dimensions(file_path: Path, max_width: int = 4000, max_height: int = 4000):
    """Validar dimensiones de la imagen (opcional)"""
    from PIL import Image
    
    try:
        with Image.open(file_path) as img:
            width, height = img.size
            if width > max_width or height > max_height:
                return False, f"Image dimensions too large: {width}x{height}. Max allowed: {max_width}x{max_height}"
            return True, f"Valid dimensions: {width}x{height}"
    except Exception as e:
        return False, f"Error reading image dimensions: {str(e)}"

async def process_and_resize_image(
    upload_file: UploadFile, 
    subdirectory: str,
    max_size: tuple = (1200, 1200),
    quality: int = 85
) -> str:
    """Process image with resizing and optimization (opcional)"""
    try:
        from PIL import Image
        import io
        
        # Leer imagen
        contents = await upload_file.read()
        
        # Validar tamaño
        if len(contents) > MAX_FILE_SIZE:
            raise HTTPException(status_code=400, detail="File too large")
        
        # Abrir imagen
        image = Image.open(io.BytesIO(contents))
        
        # Convertir a RGB si es necesario (para JPEG)
        if image.mode in ("RGBA", "P"):
            image = image.convert("RGB")
        
        # Redimensionar manteniendo proporción
        image.thumbnail(max_size, Image.Resampling.LANCZOS)
        
        # Generar nombre único
        file_extension = get_file_extension(upload_file.content_type)
        filename = f"{uuid.uuid4()}{file_extension}"
        file_path = UPLOAD_DIR / subdirectory / filename
        
        # Guardar imagen optimizada
        image.save(
            file_path,
            format=image.format or 'JPEG',
            optimize=True,
            quality=quality
        )
        
        return f"/uploads/{subdirectory}/{filename}"
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing image: {str(e)}"
        )