# 🚀 INICIO RÁPIDO - MISPA 2025

## ✅ Ya tienes TODO listo

Este repositorio contiene un sistema BI completo que resuelve el problema de **orphan IDs** (82.6% → 0%).

---

## 📋 En tu máquina local (3 pasos):

### 1️⃣ Instalar

```bash
pip install -r requirements.txt
```

### 2️⃣ Analizar tu sistema actual

```bash
python scripts/analizar_supabase_actual.py
```

**Esto te dirá:**
- ✓ Cuántos registros tienes en cada tabla
- ✓ Si tienes orphan IDs (y cuántos)
- ✓ Estado de salud de tu sistema

**Resultado esperado:**
```
📊 Tu Sistema Actual - Datos Reales
┌───────────────────┬───────────┐
│ Tabla             │ Registros │
├───────────────────┼───────────┤
│ productos         │     1,234 │
│ variantes         │     5,678 │
│ ...               │       ... │
└───────────────────┴───────────┘

Validación de Integridad Referencial
┌──────────────────────┬────────┬─────────┬──────────┐
│ Check                │ Total  │ Orphans │ % Orphan │
├──────────────────────┼────────┼─────────┼──────────┤
│ variantes→productos  │  5,678 │     123 │     2.2% │
└──────────────────────┴────────┴─────────┴──────────┘
```

### 3️⃣ Ejecutar extracción atómica

```bash
python run_extraction.py --validate
```

**Resultado:**
- ✓ 0% orphan IDs garantizado
- ✓ Todos los registros con mismo batch_id
- ✓ Validación automática antes de cargar

---

## 🎯 ¿Qué hacer según el resultado?

### Si tienes orphan IDs (> 0%)

**Opción A: Sistema nuevo (recomendado)**
```bash
# 1. Ejecutar migraciones SQL en Supabase
#    (copiar/pegar en SQL Editor)
supabase/migrations/001_bronze_layer.sql
supabase/migrations/002_silver_layer.sql
supabase/migrations/003_gold_layer.sql

# 2. Extraer con sistema nuevo
python run_extraction.py --validate

# 3. ¡0% orphan IDs!
```

**Opción B: Integrar con sistema actual**
- Usar solo el extractor atómico
- Cargar a tus tablas existentes
- Preservar vistas y forecasts

### Si NO tienes orphan IDs (0%)

¡Tu sistema está bien! Pero puedes:
- Usar el nuevo extractor para mantener 0%
- Agregar validación automática
- Tener trazabilidad con batch_id

---

## 📚 Otros comandos útiles

```bash
# Ver demo con datos sintéticos (sin conexión)
python demo_completo.py

# Probar conexión Bsale
python scripts/test_bsale_connection.py

# Ver guía completa de uso
python scripts/guia_uso.py

# Iniciar API REST
uvicorn src.api.main:app --reload --port 8000
# Docs: http://localhost:8000/docs
```

---

## 🔑 Configuración (ya está lista)

Tu `.env` tiene todo configurado:
- ✓ `BSALE_TOKEN` - Para extraer de Bsale
- ✓ `SUPABASE_URL` - Tu base de datos
- ✓ `SUPABASE_SERVICE_KEY` - Acceso completo

---

## 📖 Documentación Completa

- `README.md` - Visión general del proyecto
- `SETUP.md` - Guía detallada (16 páginas)
- `ARCHITECTURE.md` - Arquitectura técnica
- `RESUMEN_SESION.md` - Qué se construyó

---

## ⚡ Resumen de 30 segundos

1. **Problema:** 82.6% orphan IDs en sistema anterior
2. **Solución:** Extracción atómica (mismo batch_id para todos)
3. **Resultado:** 0% orphan IDs garantizado
4. **Cómo usar:**
   ```bash
   python scripts/analizar_supabase_actual.py  # Ver estado actual
   python run_extraction.py --validate         # Extraer sin orphans
   ```

---

## 🎉 ¡Eso es todo!

Ejecuta `analizar_supabase_actual.py` primero para ver el diagnóstico de tu sistema.

**¿Dudas?** Revisa la documentación en `SETUP.md` o `ARCHITECTURE.md`.

---

**Branch:** `claude/setup-mispa-bi-system-01Y74VKSeP9GCygDFJneYWqG`
**Sistema:** MISPA 2025 - Business Intelligence sin orphan IDs
