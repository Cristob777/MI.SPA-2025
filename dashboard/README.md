# MISPA 2025 - Dashboard BI

Dashboard profesional con análisis comparativos, proyecciones y KPIs.

## 🚀 Inicio Rápido

### 1. Instalar dependencias

```bash
cd dashboard
npm install
```

### 2. Iniciar API Backend

En otra terminal:
```bash
cd ..
uvicorn src.api.main:app --reload --port 8000
```

### 3. Iniciar Dashboard

```bash
npm run dev
```

Abre: http://localhost:3000

## 📊 Características

### KPIs en Tiempo Real
- Ventas totales
- Cantidad de ventas
- Ticket promedio
- Productos activos

### Análisis Comparativo
- **Comparación por marca** (BlueFishing vs EpicBike)
- Gráficos de barras con múltiples series
- Evolución mensual por canal

### Proyecciones
- **Forecast de ventas** (próximos 3 meses)
- Proyección lineal basada en tendencia
- Visualización con línea punteada

### Top Productos
- Top 10 productos más vendidos
- Análisis de unidades vs monto
- Precio promedio calculado

### Tabla Detallada
- Información completa de productos
- Filtrado por marca
- Métricas clave por producto

## 🎨 Tecnologías

- **Next.js 14** - Framework React
- **Recharts** - Gráficos interactivos
- **Tailwind CSS** - Estilos
- **TypeScript** - Tipado estático
- **Lucide React** - Iconos

## 📡 Conexión a API

El dashboard se conecta automáticamente a:
```
http://localhost:8000/api/v1/
```

Endpoints utilizados:
- `/api/v1/ventas/por-mes` - Ventas mensuales
- `/api/v1/top-productos` - Top productos
- `/api/v1/productos` - Catálogo
- `/api/v1/stock` - Inventario

## 🔧 Configuración

Puedes cambiar la URL de la API en `.env.local`:

```bash
NEXT_PUBLIC_API_URL=http://tu-api-url:8000
```

## 📈 Próximas Mejoras

- [ ] Filtros por fecha
- [ ] Comparación Year-over-Year
- [ ] Análisis de stock crítico
- [ ] Alertas y notificaciones
- [ ] Exportar reportes PDF
- [ ] Dashboard de clientes
- [ ] Análisis de rentabilidad

## 🎯 Uso

1. Asegúrate que la API esté corriendo
2. El dashboard se actualiza automáticamente
3. Todos los gráficos son interactivos
4. Hover sobre los gráficos para ver detalles

## 💡 Tips

- Los gráficos son responsivos
- Funciona en mobile/tablet/desktop
- Datos en tiempo real desde tu Supabase
- Proyecciones actualizadas automáticamente
