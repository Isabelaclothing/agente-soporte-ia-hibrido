# 🏢 Centro de Soporte Híbrido v9.0 (Regex & LLM Architecture)

¡Bienvenido! Este es un sistema de **Agente de Soporte Técnico Autónomo** diseñado para plataformas de e-commerce. La aplicación combina la flexibilidad de un Modelo de Lenguaje Grande (LLM) con la rigidez matemática de filtros lógicos en Python para garantizar una captura de datos 100% limpia y segura.

🚀 **Link del Proyecto en Producción (Cloud):** [https://huggingface.co/spaces/deltaeze/soporte-tienda-ropa]

---

## 🧠 Arquitectura del Sistema (Plan de Vuelo Lógico)

El sistema opera bajo un control de fases estricto gestionado por el backend en Python, dividiendo la experiencia del usuario en dos etapas críticas para evitar la amnesia conversacional común en los bots tradicionales:

1. **Fase 1: Validación y Bloqueo por Regex**
   - El bot mantiene un rol estricto de captura.
   - Se utiliza una expresión regular (`re.search`) para escanear la entrada del usuario en busca de un patrón exacto de 4 dígitos.
   - Hasta que el usuario no proporciona un número físico válido, el "candado lógico" permanece abierto y se bloquea cualquier desvío de tema.
2. **Fase 2: Extractor Estructurado (JSON)**
   - Una vez cerrado el candado, el sistema cambia dinámicamente el prompt del sistema.
   - Un segundo agente analiza el motivo del reclamo y genera un objeto JSON estructurado en segundo plano para clasificar la incidencia.

---

## 🛡️ Características de Ciberseguridad e Ingeniería de Software

- **Guardrail de Longitud:** Filtro que bloquea mensajes mayores a 150 caracteres para prevenir ataques de denegación de servicio (DoS) en los tokens de la API.
- **Lista Negra de Inyecciones (Prompt Injection Defense):** Bloqueo automático del chat si se detectan palabras clave maliciosas como _override, bypass, ignore instructions_, protegiendo las reglas del negocio.
- **Persistencia de Datos (Base de Datos Real):** Conexión nativa con archivos relacionales `CSV` para actualización, escritura y lectura de estados en tiempo real.

---

## 🛠️ Tecnologías Utilizadas

- **Python 3.10+** (Lógica central y Regex)
- **Groq API** (Modelo Llama 3.1 8B Instant de ultra-baja latencia)
- **Gradio** (Interfaz de usuario web adaptable a dispositivos móviles)
- **Hugging Face Spaces** (Servidor de despliegue en la nube)
