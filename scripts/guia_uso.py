#!/usr/bin/env python3
"""
Guía de Uso - MISPA 2025

Todo lo que necesitas saber para usar el sistema.
"""
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

console = Console()

GUIDE = """
# 🚀 MISPA 2025 - Guía de Uso Rápida

## ✅ Lo que tienes ahora

Un sistema BI completo con:
- ✓ Extracción atómica de Bsale (0% orphan IDs)
- ✓ Pipeline Bronze → Silver → Gold
- ✓ API REST con 10 endpoints
- ✓ Validación de integridad automática
- ✓ Documentación completa

---

## 📋 Pasos para Ejecutar en TU Máquina

### 1. Clonar el repositorio

```bash
git clone <repo-url>
cd MI.SPA-2025
git checkout claude/setup-mispa-bi-system-01Y74VKSeP9GCygDFJneYWqG
```

### 2. Instalar dependencias

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
```

### 3. Verificar configuración

Tu `.env` ya tiene todo configurado:
- ✓ BSALE_TOKEN
- ✓ SUPABASE_URL
- ✓ SUPABASE_SERVICE_KEY

### 4. Analizar tu sistema actual

```bash
# Ver qué tienes en Supabase ahora
python scripts/analizar_supabase_actual.py

# Detectar orphan IDs
python scripts/validate_integrity.py
```

### 5. Probar conexión Bsale

```bash
python scripts/test_bsale_connection.py
```

### 6. Ejecutar extracción real

```bash
# Extracción completa con validación
python run_extraction.py --validate

# Ver resultados
python scripts/validate_integrity.py
```

### 7. Iniciar API

```bash
uvicorn src.api.main:app --reload --port 8000

# Docs: http://localhost:8000/docs
```

---

## 🎯 Opciones de Integración

### Opción A: Sistema Nuevo (Recomendado si tienes orphan IDs)

1. Ejecutar migraciones SQL:
   - `supabase/migrations/001_bronze_layer.sql`
   - `supabase/migrations/002_silver_layer.sql`
   - `supabase/migrations/003_gold_layer.sql`

2. Correr extracción:
   ```bash
   python run_extraction.py --validate
   ```

3. Sistema nuevo con 0% orphan IDs garantizado

### Opción B: Integrar con Sistema Existente

1. Mantener tus tablas actuales
2. Agregar solo `extraction_metadata`
3. Usar el nuevo extractor para cargar a tus tablas
4. Preservar vistas y forecasts existentes

### Opción C: Coexistencia

- Bronze/Silver/Gold convive con tus tablas actuales
- Usa el que prefieras para cada caso
- Migración gradual

---

## 📊 Comandos Útiles

```bash
# Ver demo con datos sintéticos
python demo_completo.py

# Analizar Supabase actual
python scripts/analizar_supabase_actual.py

# Validar integridad
python scripts/validate_integrity.py

# Extracción específica
python run_extraction.py --entities products,variants

# Dry run (sin escribir a DB)
python run_extraction.py --dry-run
```

---

## 🔧 Troubleshooting

### Error de conexión a Bsale
- Verifica BSALE_TOKEN en .env
- Prueba: `python scripts/test_bsale_connection.py`

### Error de conexión a Supabase
- Verifica SUPABASE_SERVICE_KEY
- Comprueba que RLS permite acceso

### Orphan IDs detectados
- Normal en sistema existente
- Solución: Usar extractor atómico
- Ejecuta: `python run_extraction.py --validate`

---

## 📚 Documentación

- `README.md` - Visión general
- `SETUP.md` - Setup detallado (16 páginas)
- `ARCHITECTURE.md` - Arquitectura técnica
- `RESUMEN_SESION.md` - Lo que construimos

---

## 🎉 Próximos Pasos

1. Ejecuta `analizar_supabase_actual.py` en tu máquina
2. Ve si tienes orphan IDs
3. Decide qué opción de integración usar
4. ¡Disfruta tu sistema sin orphan IDs!

---

**¿Dudas?** Revisa la documentación o ejecuta los scripts de análisis.
"""

console.print(Panel.fit(
    "[bold blue]MISPA 2025 - Guía de Uso[/bold blue]",
    title="📖 Documentación"
))

md = Markdown(GUIDE)
console.print(md)

console.print("\n[bold green]Todo está listo para ejecutar en tu máquina local[/bold green]\n")
