# Guía de Contribución

## Antes de contribuir

1. Asegúrate de tener configurado pre-commit:
```bash
   pre-commit install
```

2. Ejecuta los tests localmente:
```bash
   pytest tests/ -v
```

## Estándares de código

- **Formateo:** Black (88 caracteres por línea)
- **Linting:** Ruff
- **Tests:** pytest con >80% cobertura para nuevo código
- **Commits:** Mensajes descriptivos en español

## Pull Request

1. Fork y crea branch desde `main`
2. Nombre del branch: `feature/descripcion` o `fix/descripcion`
3. Commits atómicos y descriptivos
4. Todos los tests deben pasar
5. Actualizar documentación si es necesario
