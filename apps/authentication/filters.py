from .models import CustomUser
from src.utils import generate_filter_set

CustomUserFilter = generate_filter_set(CustomUser)
