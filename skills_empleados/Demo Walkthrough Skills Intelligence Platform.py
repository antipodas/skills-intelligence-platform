# Databricks notebook source
# DBTITLE 1,Portada y Estructura
# MAGIC %md
# MAGIC # 🎬 Demo Ejecutiva, Skills Intelligence Platform
# MAGIC
# MAGIC ## Metadatos
# MAGIC
# MAGIC | Campo | Valor |
# MAGIC |-------|-------|
# MAGIC | **Duración total** | 12 minutos |
# MAGIC | **Audiencia** | Global Talent Leadership (CHRO, VP People, Head of Talent) |
# MAGIC | **Tono** | Ejecutivo-narrativo. Mínima jerga técnica. Máximo impacto visual. |
# MAGIC | **Idioma** | Castellano (100%) |
# MAGIC | **Entregable** | De skills desconectadas a inteligencia accionable en 12 minutos |
# MAGIC | **Setup necesario** | App Gradio (7 tabs) + SQL Warehouse Serverless |
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## Estructura de la Demo (7 actos)
# MAGIC
# MAGIC | # | Acto | Duración | Tab de la App | Mensaje clave |
# MAGIC |---|------|----------|---------------|---------------|
# MAGIC | 1 | El Problema | 1:00 | Home → KPIs | Skills autodeclaradas en sistemas desconectados. Sin normalización ni validación. |
# MAGIC | 2 | Taxonomía Universal | 2:00 | Taxonomía → Sunburst | IA crea taxonomía unificada en 5 idiomas. Detección de skills emergentes. |
# MAGIC | 3 | Perfil 360 + Trust Lens | 2:00 | People 360 → Radar | Confidence score validado por evidencia. Trust Lens diferencia verificado vs declarado. |
# MAGIC | 4 | Gap Analysis | 2:00 | Gap Intelligence → Heatmap | Gaps por departamento. Next Best Action con upskilling priorizado. |
# MAGIC | 5 | Recruiting Match | 2:00 | Recruiting → Shortlist | Ranking: skills exactas, adyacentes, potencial. Explicabilidad total. |
# MAGIC | 6 | AI Copilot | 2:00 | Copilot → Pregunta | Genie SQL para analytics conversacional en lenguaje natural. |
# MAGIC | 7 | Impacto | 1:00 | Home → Cierre | Menor time-to-fill, mejor retención, workforce planning basado en datos. |
# MAGIC | | **TOTAL** | **12 min** | | |

# COMMAND ----------

# DBTITLE 1,Opening Script
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 🎤 OPENING (antes de la pantalla 1)
# MAGIC
# MAGIC ### Frase de apertura (elegir una)
# MAGIC
# MAGIC > **Opción A (provocadora):**
# MAGIC > "Levantad la mano si alguna vez habéis intentado saber qué skills tiene realmente vuestra organización… y os habéis encontrado con un Excel desactualizado de hace 18 meses."
# MAGIC
# MAGIC > **Opción B (dato duro):**
# MAGIC > "El 73% de las empresas dice que tiene un skills gap crítico. Pero solo el 14% puede decirte exactamente QUÉ skills faltan, DÓNDE y QUÉ hacer al respecto. Hoy os muestro cómo pasar del 73% al 14%."
# MAGIC
# MAGIC > **Opción C (historia):**
# MAGIC > "Hace tres meses, un hiring manager nos pidió 'alguien con Spark, nivel senior, que pueda moverse a Madrid'. Tardamos 2 semanas en dar una respuesta que resultó estar incompleta. Hoy esa respuesta tarda 15 segundos y viene con explicación."
# MAGIC
# MAGIC ### Transición al Acto 1:
# MAGIC > "Dejadme que os enseñe cómo hemos pasado de *no saber* a *saber con confianza*. Todo en una sola app, 7 pasos, 12 minutos."

# COMMAND ----------

# DBTITLE 1,Acto 1 - Dolor Actual
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## ACTO 1, El Problema (1:00)
# MAGIC
# MAGIC ### Pantalla
# MAGIC **App → Command Center** (Home con KPIs)
# MAGIC
# MAGIC ### Lo que se ve:
# MAGIC - 6 KPIs auto-cargados: Empleados Perfilados, Skills en Catálogo, Gaps Críticos, Strong Fits, Confianza Media, Expert Verified
# MAGIC - Gráfico Confidence Tiers (distribución)
# MAGIC - Top Gaps Críticos (barras)
# MAGIC - Distribución por departamento
# MAGIC
# MAGIC ### Narrativa:
# MAGIC
# MAGIC > "Abro la app y en 2 segundos tengo la foto completa. Pero fijaos en lo que estos números nos dicen realmente…"
# MAGIC
# MAGIC > *(Señalar KPI Gaps Críticos)*
# MAGIC > "Skills autodeclaradas en sistemas desconectados. Sin normalización ni validación. ¿Cuántas de estas skills son reales? ¿Cuántas son autodeclaraciones de hace 18 meses?"
# MAGIC
# MAGIC ### Preguntas que NO podíamos responder antes:
# MAGIC
# MAGIC > 1. "¿Cuánto confío en que María realmente sabe Kubernetes al nivel que dice?"
# MAGIC > 2. "¿Quién de mi equipo podría cubrir la vacante de ML Engineer sin contratar fuera?"
# MAGIC > 3. "¿Qué skills nos van a faltar en 6 meses si no actuamos ya?"
# MAGIC
# MAGIC ### Frase puente:
# MAGIC > "Un dashboard te dice QUÉ TIENES. Lo que necesitamos es una plataforma que te diga QUÉ SIGNIFICA, QUÉ TE FALTA y QUÉ HACER. Eso es lo que vamos a ver en los próximos 11 minutos."
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Transición al Acto 2:
# MAGIC > "Empecemos por la base: ¿cómo convertimos un caos de skills en un lenguaje común?"

# COMMAND ----------

# DBTITLE 1,Acto 3 - Taxonomía y Normalización
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## ACTO 2, Taxonomía Universal (2:00)
# MAGIC
# MAGIC ### Pantalla
# MAGIC **App → Tab Taxonomía** (Sunburst + Before/After + Búsqueda)
# MAGIC
# MAGIC ### Lo que se ve:
# MAGIC - **Sunburst jerárquico** L1/L2: visualización completa del catálogo de skills por categoría
# MAGIC - **Tabla Before/After**: skill original (ej: "Gestión de equipos") → canónica ("Team Management") → categoría L1
# MAGIC - **Búsqueda semántica**: escribir "kubernetes" → encuentra por sinónimo ("k8s")
# MAGIC
# MAGIC ### Narrativa:
# MAGIC
# MAGIC > "La IA crea una taxonomía unificada en 5 idiomas. Deteccción de skills emergentes automática."
# MAGIC
# MAGIC > *(Abrir búsqueda → escribir "kubernetes")*
# MAGIC > "Escribo 'kubernetes' y encuentra también 'k8s', 'K8', 'contenedores orquestados'. Sinónimos resueltos automáticamente."
# MAGIC
# MAGIC > *(Señalar Sunburst)*
# MAGIC > "En esta visualización jerárquica veis toda la organización de skills: L1 categoría, L2 subcategoría. Technology domina, con Data Engineering como bloque principal."
# MAGIC
# MAGIC > *(Señalar tabla Before/After)*
# MAGIC > "Y aquí el viaje completo: un empleado escribe 'Gestión de equipos' en español y el sistema mapea automáticamente a 'Team Management', nuestra skill canónica. Sin intervención humana."
# MAGIC
# MAGIC ### Demo actions:
# MAGIC 1. Abrir Tab Taxonomía → Sunburst se carga automáticamente
# MAGIC 2. Escribir "kubernetes" en el buscador → mostrar que resuelve sinónimos
# MAGIC 3. Señalar tabla Before/After → normalización multiidioma
# MAGIC
# MAGIC ### Insight esperado:
# MAGIC El catálogo no es estático: crece, se autogestiona, y detecta tendencias emergentes.
# MAGIC
# MAGIC ### Frase clave:
# MAGIC > "No es un Excel con un listado. Es un catálogo vivo que entiende sinónimos en 5 idiomas y propone evolución."
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Transición al Acto 3:
# MAGIC > "Bien, tenemos el lenguaje común. ¿Pero cuánto confío en cada skill? Vamos al perfil individual."

# COMMAND ----------

# DBTITLE 1,Acto 5 - Validación y Confianza
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## ACTO 3, Perfil 360 + Trust Lens (2:00)
# MAGIC
# MAGIC ### Pantalla
# MAGIC **App → Tab People 360** (seleccionar EMP-0001)
# MAGIC
# MAGIC ### Lo que se ve:
# MAGIC - **Radar de competencias**: cada eje es una skill, el radio es el Confidence Score (0-100)
# MAGIC - **Trust Lens**: diferencia visual entre skills verificadas (evidencia múltiple) vs solo autodeclaradas
# MAGIC - **Gaps vs Rol**: skills que le faltan respecto a los requisitos de su job title
# MAGIC - **Fuentes de evidencia**: total_evidence_count por skill (CV, certificación, endorsement, self)
# MAGIC
# MAGIC ### Narrativa:
# MAGIC
# MAGIC > "Confidence score validado por evidencia. Trust Lens diferencia verificado vs declarado."
# MAGIC
# MAGIC > *(Seleccionar EMP-0001 en el dropdown)*
# MAGIC > "Este es el perfil de nuestro Data Engineer. Cada punto del radar es una skill con su score de confianza. Pero fijaos en los colores…"
# MAGIC
# MAGIC > *(Señalar Trust Lens)*
# MAGIC > "Las skills en azul fuerte tienen validación múltiple: certificación + endorsement de manager + evidencia reciente. Las claras son solo autodeclaraciones. La diferencia entre 'dice que sabe' y 'sabemos que sabe'."
# MAGIC
# MAGIC > *(Señalar Gaps)*
# MAGIC > "Y aquí abajo: las skills que le faltan respecto a su rol. No es un juicio, es un dato accionable para su próximo plan de desarrollo."
# MAGIC
# MAGIC ### Demo actions:
# MAGIC 1. Tab People 360 → Seleccionar EMP-0001 del dropdown
# MAGIC 2. Señalar radar → explicar que cada eje = skill, radio = confidence
# MAGIC 3. Señalar colores Trust Lens → verificado vs declarado
# MAGIC 4. Señalar sección gaps → lo que le falta vs requisitos del rol
# MAGIC
# MAGIC ### Insight esperado:
# MAGIC No todas las declaraciones valen igual. El sistema cuantifica la confianza y señala dónde actuar.
# MAGIC
# MAGIC ### Frase clave:
# MAGIC > "No nos creemos todo lo que dice un CV. Medimos, validamos y le ponemos un número. Eso es la diferencia entre datos y conocimiento."
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Transición al Acto 4:
# MAGIC > "Bien, conozco el perfil individual. ¿Pero qué pasa a nivel de departamento? ¿Dónde están los gaps críticos?"

# COMMAND ----------

# DBTITLE 1,Acto 6 - Perfil Enriquecido con IA
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## ACTO 4, Gap Analysis (2:00)
# MAGIC
# MAGIC ### Pantalla
# MAGIC **App → Tab Gap Intelligence** (seleccionar departamento "Data & AI")
# MAGIC
# MAGIC ### Lo que se ve:
# MAGIC - **Heatmap departamento × skill**: severidad de gap por colores (rojo = critical, amarillo = moderate, verde = strength)
# MAGIC - **Filtro de departamento**: dropdown para cambiar la vista
# MAGIC - **Next Best Action**: acciones de upskilling priorizadas por impacto
# MAGIC - **Métricas agregadas**: total gaps críticos, moderados, fortalezas
# MAGIC
# MAGIC ### Narrativa:
# MAGIC
# MAGIC > "Gaps por departamento. Next Best Action con upskilling priorizado."
# MAGIC
# MAGIC > *(Seleccionar "Data & AI" en el dropdown)*
# MAGIC > "Fijaos en el mapa de calor: rojo = gap crítico, acción inmediata. 'Kubernetes' y 'MLOps' son rojos generalizados. Esto no es un problema de una persona, es un problema de capacidad organizativa."
# MAGIC
# MAGIC > *(Señalar Next Best Action)*
# MAGIC > "Y aquí la clave: el sistema no solo detecta el problema, sino que prioriza la solución. 'Prioridad 1: formación Kubernetes para 8 personas del equipo Data & AI. Impacto: reduce 3 gaps críticos.'"
# MAGIC
# MAGIC > *(Cambiar a otro departamento, "Technology")*
# MAGIC > "Cambio de departamento y el mapa se recalcula. Aquí el patrón es distinto: Cloud Architecture es el gap dominante."
# MAGIC
# MAGIC ### Demo actions:
# MAGIC 1. Tab Gap Intelligence → Seleccionar "Data & AI"
# MAGIC 2. Señalar celdas rojas del heatmap → explicar severidad
# MAGIC 3. Señalar Next Best Action → priorización automática
# MAGIC 4. Cambiar a "Technology" → mostrar que cada departamento tiene un perfil de gaps diferente
# MAGIC
# MAGIC ### Insight esperado:
# MAGIC Los gaps no son individuales: son patrones organizativos que requieren estrategia, no reacción.
# MAGIC
# MAGIC ### Frase clave:
# MAGIC > "No se trata de 'a María le falta Kubernetes'. Se trata de 'la organización tiene un déficit estructural en Kubernetes que afecta a 8 personas y 3 proyectos'. Eso es workforce planning real."
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Transición al Acto 5:
# MAGIC > "Bien, sé dónde están los gaps. ¿Y si tengo una vacante abierta? ¿A quién pongo?"

# COMMAND ----------

# DBTITLE 1,Acto 7 - Matching de Vacantes
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## ACTO 5, Recruiting Match (2:00)
# MAGIC
# MAGIC ### Pantalla
# MAGIC **App → Tab Recruiting** (slider ≥60, departamento "Technology")
# MAGIC
# MAGIC ### Lo que se ve:
# MAGIC - **Stats de recruiting**: vacantes abiertas, candidatos evaluados, strong fits
# MAGIC - **Shortlist interactiva**: tabla con ranking de candidatos filtrada por fit score mínimo
# MAGIC - **Columnas explicables**: matched_skills (exactas), adjacent_skills (adyacentes), learning_potential (potencial)
# MAGIC - **Match Tier**: Gold / Silver / Bronze según fit total
# MAGIC - **Slider de score mínimo**: filtrar en tiempo real
# MAGIC
# MAGIC ### Narrativa:
# MAGIC
# MAGIC > "Ranking: skills exactas, adyacentes, potencial. Explicabilidad total."
# MAGIC
# MAGIC > *(Ajustar slider a ≥60)*
# MAGIC > "Filtro candidatos con fit score mínimo 60. La tabla se actualiza en tiempo real. Fijaos en las columnas: no es un número opaco."
# MAGIC
# MAGIC > *(Señalar columnas)*
# MAGIC > "'Matched Skills': las que coinciden exactamente con la vacante. 'Adjacent': skills cercanas que demuestran potencial. 'Learning Potential': el gap que podría cerrar con formación de 2-3 meses."
# MAGIC
# MAGIC > *(Señalar Match Tier)*
# MAGIC > "Gold = candidato listo hoy. Silver = necesita 1-2 meses de upskilling. Bronze = potencial a 6 meses. El recruiter decide con información, no con intuición."
# MAGIC
# MAGIC ### Demo actions:
# MAGIC 1. Tab Recruiting → Seleccionar departamento "Technology"
# MAGIC 2. Mover slider a ≥60 → shortlist se filtra en tiempo real
# MAGIC 3. Señalar columnas matched/adjacent/learning → explicar cada capa
# MAGIC 4. Señalar badges Gold/Silver/Bronze → interpretación ejecutiva
# MAGIC
# MAGIC ### Insight esperado:
# MAGIC El matching no es un número: es una explicación multicapa que el recruiter puede usar para tomar decisiones informadas.
# MAGIC
# MAGIC ### Frase clave:
# MAGIC > "No te doy un ranking opaco. Te digo POR QUÉ cada candidato está ahí, QUÉ le falta, y CUÁNTO tardaría en estar listo. Decisiones informadas, no corazonadas."
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Transición al Acto 6:
# MAGIC > "¿Y si no queréis navegar tabs? ¿Y si simplemente preguntáis en castellano y obtenéis la respuesta? Eso es el Copilot."

# COMMAND ----------

# DBTITLE 1,Acto 8 - App con Agentes
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## ACTO 6, AI Copilot (2:00)
# MAGIC
# MAGIC ### Pantalla
# MAGIC **App → Tab AI Copilot** (Genie SQL para analytics conversacional)
# MAGIC
# MAGIC ### Lo que se ve:
# MAGIC - Panel de chat con chips de sugerencias pre-built
# MAGIC - Genie Space convirtiendo preguntas en SQL real
# MAGIC - Respuestas con datos en tiempo real contra las tablas Gold
# MAGIC
# MAGIC ### Narrativa:
# MAGIC
# MAGIC > "Todo lo que habéis visto, datos, validaciones, matching, converge aquí. Un único punto de entrada donde cualquier HRBP, manager o recruiter pregunta en lenguaje natural y obtiene respuestas basadas en datos reales. Sin código, sin dependencia de IT."
# MAGIC
# MAGIC ### Secuencia de preguntas en VIVO (5 preguntas, de fácil a estratégica):
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC #### Pregunta 1, Consulta directa (warm-up):
# MAGIC > **`"¿Cuántos empleados tenemos perfilados en total?"`**
# MAGIC
# MAGIC *Esperado:* Respuesta numérica directa (1.441 empleados).
# MAGIC
# MAGIC *Comentar:* "Lo básico: una pregunta simple que demuestra que el sistema está conectado a datos reales."
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC #### Pregunta 2, Ranking (impacto):
# MAGIC > **`"Top 5 candidatos para ML Engineer"`**
# MAGIC
# MAGIC *Esperado:* Tabla con employee_id, nombre, score, matched_skills, adjacent_skills, learning_potential.
# MAGIC
# MAGIC *Comentar:* "Genie genera el SQL, ejecuta contra la tabla gold_recruiting_shortlist, y devuelve el ranking con explicación multicapa. En segundos."
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC #### Pregunta 3, Análisis de gaps:
# MAGIC > **`"¿Qué skills tienen Critical Shortage en Technology?"`**
# MAGIC
# MAGIC *Esperado:* Lista de 3-5 skills donde demanda > oferta (ej: Kubernetes, MLOps, Cloud Architecture).
# MAGIC
# MAGIC *Comentar:* "Esto antes requería un analista creando un informe ad-hoc. Ahora cualquier manager lo pregunta directamente."
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC #### Pregunta 4, Estratégica (la pregunta estrella):
# MAGIC > **`"¿Qué porcentaje de skills en Technology están validadas vs autodeclaradas?"`**
# MAGIC
# MAGIC *Esperado:* Desglose por confidence_tier mostrando qué proporción está respaldada por evidencia vs solo autodeclaración.
# MAGIC
# MAGIC *Comentar:* "Fijaos: no solo dice 'cuántas', sino la CALIDAD del dato. Esto es lo que diferencia información de inteligencia."
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC #### Pregunta 5, Libre (dejar que la audiencia pregunte):
# MAGIC > **Invitar a la audiencia**: "¿Qué queréis saber de vuestros datos? Preguntad lo que se os ocurra."
# MAGIC
# MAGIC *Comentar:* "El momento wow es cuando responde algo que NO estaba preparado. Eso demuestra que es real, no un mockup."
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Banco de preguntas de respaldo (si la audiencia no pregunta):
# MAGIC
# MAGIC | Nivel | Pregunta | Qué demuestra |
# MAGIC |-------|----------|---------------|
# MAGIC | Básico | "¿Qué skills tiene EMP-0001?" | Lookup individual |
# MAGIC | Medio | "Empleados con más de 3 gaps críticos" | Filtro compuesto |
# MAGIC | Avanzado | "Compara madurez de skills entre Data & AI y Technology" | Benchmarking |
# MAGIC | Estratégico | "Si solo puedo hacer 3 upskilling, ¿cuáles priorizo?" | Priorización inteligente |
# MAGIC
# MAGIC ### Insight esperado:
# MAGIC El Copilot convierte lenguaje natural en SQL real contra datos de producción. No es un chatbot genérico, es analytics conversacional sobre TU dato.
# MAGIC
# MAGIC ### Frase clave:
# MAGIC > "No necesitáis pedir un informe. No necesitáis saber SQL. Preguntáis en castellano y obtenéis la respuesta en segundos. Esa es la democratización real de los datos."
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Transición al Acto 7:
# MAGIC > "Resumamos el impacto. ¿Qué hemos conseguido?"

# COMMAND ----------

# DBTITLE 1,Acto 10 - Cierre Ejecutivo
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## ACTO 7, Impacto (1:00)
# MAGIC
# MAGIC ### Pantalla
# MAGIC **App → Command Center** (volver al Home para cerrar el círculo)
# MAGIC
# MAGIC ### Narrativa de cierre:
# MAGIC
# MAGIC > "Menor time-to-fill, mejor retención, workforce planning basado en datos."
# MAGIC
# MAGIC > "En 12 minutos habéis visto el viaje completo, todo dentro de una única app:"
# MAGIC >
# MAGIC > 1. **El problema** → Skills desconectadas, sin validación, sin inteligencia
# MAGIC > 2. **Taxonomía** → Lenguaje común en 5 idiomas, sinónimos resueltos por IA
# MAGIC > 3. **Perfil 360** → Confidence Score con Trust Lens, verificado vs declarado
# MAGIC > 4. **Gap Analysis** → Heatmap por departamento con Next Best Action
# MAGIC > 5. **Recruiting** → Shortlist explicable: exactas, adyacentes, potencial
# MAGIC > 6. **Copilot** → Pregunta en castellano, respuesta en segundos, SQL real
# MAGIC
# MAGIC ### Dato final de impacto:
# MAGIC
# MAGIC > "Antes: 2 semanas para responder '¿quién cubre esta vacante?'. Ahora: **15 segundos con explicación**."  
# MAGIC > "Antes: Excel actualizado una vez al año. Ahora: **perfil vivo actualizado con cada acción**."  
# MAGIC > "Antes: decisiones basadas en intuición. Ahora: **decisiones basadas en evidencia cuantificable**."  
# MAGIC
# MAGIC ### Cierre emocional:
# MAGIC
# MAGIC > "No hemos sustituido a las personas. Hemos dado superpoderes a los equipos de People para que tomen decisiones con la misma precisión que un equipo de datos. Esa es la democratización real de la IA."
# MAGIC
# MAGIC ### Call to action:
# MAGIC
# MAGIC > "¿Preguntas? ¿Con qué caso de vuestro equipo queréis empezar?"
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## Resumen de Tiempos Final
# MAGIC
# MAGIC | # | Acto | Tab | Duración | Acumulado |
# MAGIC |---|------|-----|----------|----------|
# MAGIC | 1 | El Problema | Home → KPIs | 1:00 | 1:00 |
# MAGIC | 2 | Taxonomía Universal | Taxonomía → Sunburst | 2:00 | 3:00 |
# MAGIC | 3 | Perfil 360 + Trust Lens | People 360 → Radar | 2:00 | 5:00 |
# MAGIC | 4 | Gap Analysis | Gap Intelligence → Heatmap | 2:00 | 7:00 |
# MAGIC | 5 | Recruiting Match | Recruiting → Shortlist | 2:00 | 9:00 |
# MAGIC | 6 | AI Copilot | Copilot → Pregunta | 2:00 | 11:00 |
# MAGIC | 7 | Impacto | Home → Cierre | 1:00 | **12:00** |
# MAGIC
# MAGIC *Nota: Ajustar Actos 2-5 a 1:30 cada uno si se quiere bajar a 10 min.*

# COMMAND ----------

# DBTITLE 1,Acto 8 Actualizado - App Real
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 🚀 REFERENCIA TÉCNICA, App Skills Intelligence (Desplegada en Producción)
# MAGIC
# MAGIC ### Pantalla
# MAGIC **Databricks App: Skills Intelligence** → https://<your-app-url>
# MAGIC
# MAGIC ### Arquitectura de la App
# MAGIC
# MAGIC | Componente | Tecnología | Función |
# MAGIC |-----------|-----------|--------|
# MAGIC | **UI** | Gradio + Custom CSS (Viewo Telecom Premium Light) | 6 tabs + Demo Guide, light-mode ejecutivo |
# MAGIC | **Charts** | Plotly (styled light, Viewo Telecom palette) | Bar, Sunburst, Radar, Heatmap |
# MAGIC | **AI Copilot** | Genie Space API + LLM | SQL en lenguaje natural sobre tablas Gold |
# MAGIC | **LLM** | databricks-meta-llama-3-3-70b-instruct | Narrativas, resúmenes y análisis |
# MAGIC | **Data** | Unity Catalog, `skills_demo.skills_empleados` | Bronze/Silver/Gold, 1.441 empleados |
# MAGIC | **SQL Warehouse** | Serverless (ID: <SQL_WAREHOUSE_ID>) | Consultas en tiempo real |
# MAGIC
# MAGIC ### Tabs de la App (7 secciones)
# MAGIC
# MAGIC | # | Tab | Contenido | Wow Factor |
# MAGIC |---|-----|----------|------------|
# MAGIC | 1 | **Command Center** | 6 KPIs + Confidence Tiers + Top Gaps + Dept Distribution | Dashboard ejecutivo auto-load en <2s |
# MAGIC | 2 | **Taxonomía** | Sunburst L1/L2 + Before/After normalización + Búsqueda semántica | Catálogo vivo con sinónimos multiidioma |
# MAGIC | 3 | **People 360** | Radar de competencias + Trust Lens + Gaps vs Rol | Perfil individual con Confidence Score |
# MAGIC | 4 | **Gap Intelligence** | Heatmap dept×skill + Next Best Action + Filtro departamento | Priorización de upskilling |
# MAGIC | 5 | **Recruiting** | Stats + Shortlist con slider de fit score + Match Tier | Ranking explicable multicapa |
# MAGIC | 6 | **AI Copilot** | Chat Genie con chips sugeridos + SQL en tiempo real | Analytics conversacional sin código |
# MAGIC | 7 | **Demo Guide** | Walkthrough 7 pasos + Arquitectura E2E + Tips | Self-service para presentadores |
# MAGIC
# MAGIC ### Design System: Viewo Telecom Premium Light
# MAGIC
# MAGIC - **Light-mode ejecutivo**, Fondo `#FFFFFF`, cards `#F7F9FC`, elevated `#F0F4F8` (60-30-10 rule)
# MAGIC - **Primary blues**, Azul Viewo `#0057B8` + Digital `#009FE3` (30%, titulares y CTAs)
# MAGIC - **Functional accents**, Green `#00A859` (éxito), Orange `#F28C00` (warning), Red `#E53935` (critical), Purple `#6F42C1` (governance)
# MAGIC - **Typography**, Inter, 3 pesos, large display metrics para KPIs (TEXT `#0B1F33`)
# MAGIC - **Borders suaves**, `#DCE3EA`, border-radius 10-14px, estilo consulting premium
# MAGIC - **Chips interactivos**, Suggestions pre-built para el Copilot con hover states
# MAGIC
# MAGIC ### Demo Flow con la App (7 pasos)
# MAGIC
# MAGIC ```
# MAGIC 1. Abrir App → Command Center auto-carga (6 KPIs + charts → wow inmediato)
# MAGIC 2. Tab Taxonomía → Sunburst L1/L2 + buscar "kubernetes" → encuentra por sinónimo
# MAGIC 3. Tab People 360 → Seleccionar EMP-0001 → Radar + Trust Lens + gaps
# MAGIC 4. Tab Gap Intelligence → Dropdown "Data & AI" → Heatmap por severidad
# MAGIC 5. Tab Recruiting → Slider ≥60, dept "Technology" → Shortlist con explicación
# MAGIC 6. Tab AI Copilot → "Top 5 candidatos para ML Engineer" → SQL generado en vivo
# MAGIC 7. Tab Demo Guide → Arquitectura E2E + narrativa para presentadores
# MAGIC ```
# MAGIC
# MAGIC ### Narrativa sugerida (Acto 8)
# MAGIC
# MAGIC > "Todo lo que habéis visto en dashboards separados está ahora unificado en una única app. No es un chatbot genérico, es **Genie**, que traduce preguntas de negocio a SQL real contra vuestras tablas Gold. Sin código, sin dependencia de IT."
# MAGIC >
# MAGIC > _(Hacer pregunta en Copilot)_ → "Fijaos: genera SQL real, ejecuta contra 1.441 empleados, y devuelve la respuesta en lenguaje natural. En segundos."
# MAGIC >
# MAGIC > _(Ir a People 360)_ → "Radar de competencias con Trust Lens: distingue skills verificadas de autodeclaradas. Cada punto es una skill con su Confidence Score."
# MAGIC >
# MAGIC > _(Ir a Recruiting)_ → "Shortlist explicable: no solo un número, sino QUÉ skills matchean, cuáles son adyacentes y cuál es el potencial de aprendizaje."
# MAGIC >
# MAGIC > _(Ir a Gap Intelligence)_ → "Mapa de calor por departamento: rojo = gap crítico, necesita acción inmediata. Con Next Best Action priorizado."
# MAGIC
# MAGIC ### Infraestructura desplegada
# MAGIC
# MAGIC ```
# MAGIC App Name:           skills-intelligence
# MAGIC URL:                https://<your-app-url>
# MAGIC Source Code:        /Workspace/Users/you@example.com/skills_empleados/skills-intelligence-app/
# MAGIC Architecture:       app.py → src/ (config → database → queries → services → app_builder)
# MAGIC Files:              app.py + src/ (8 módulos: config, database, queries, services, app_builder, charts, components)
# MAGIC Framework:          Gradio 4.44+ with Viewo Telecom Premium Light CSS
# MAGIC LLM Endpoint:       databricks-meta-llama-3-3-70b-instruct
# MAGIC Genie Space:        <GENIE_SPACE_ID>
# MAGIC SQL Warehouse:      <SQL_WAREHOUSE_ID> (Serverless)
# MAGIC Data Schema:        skills_demo.skills_empleados (Bronze/Silver/Gold)
# MAGIC Dashboard:          Skills Intelligence · Demo Completa (Lakeview)
# MAGIC ```
# MAGIC

# COMMAND ----------

# DBTITLE 1,Versión Ejecutiva 2 Minutos
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 🎯 VERSIÓN ELEVATOR PITCH (2 minutos para ejecutivos)
# MAGIC
# MAGIC ### Para usar en: pasillos, inicio de reunión, email ejecutivo
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC > **"¿Sabes qué skills tiene realmente tu organización?"**
# MAGIC >
# MAGIC > Hemos construido una plataforma que convierte un CV en cualquier idioma en un perfil de skills validado y accionable. En 15 segundos.
# MAGIC >
# MAGIC > **¿Cómo?**
# MAGIC >
# MAGIC > Primero, IA generativa extrae las skills de CVs en 4 idiomas y las normaliza contra un catálogo único de 68 skills. 
# MAGIC >
# MAGIC > Segundo, un sistema de confianza con 7 señales, desde endorsements de manager hasta certificaciones, le pone un score de 0 a 100 a cada skill. No nos creemos todo: medimos.
# MAGIC >
# MAGIC > Tercero, un motor de matching con 7 dimensiones conecta automáticamente talento interno con vacantes abiertas. Con explicación completa de por qué.
# MAGIC >
# MAGIC > Y cuarto, un copilot con 4 agentes especializados responde preguntas en lenguaje natural, cruzando datos cuantitativos Y políticas documentales. Con trazabilidad total.
# MAGIC >
# MAGIC > **¿Resultado?**
# MAGIC > - De 2 semanas a 15 segundos para encontrar candidatos internos
# MAGIC > - Perfiles vivos en vez de Excel muertos
# MAGIC > - Decisiones basadas en datos, no en intuición
# MAGIC >
# MAGIC > **¿Siguiente paso?**
# MAGIC > Elegid un caso real de vuestro equipo. Lo ejecutamos juntos en 30 minutos.
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## ⚡ VERSIÓN ONE-LINER
# MAGIC
# MAGIC > *"Convertimos CVs en 4 idiomas en perfiles de skills validados con IA, y los matcheamos contra vacantes con explicación completa. De PDF a decisión en 15 segundos."*

# COMMAND ----------

# DBTITLE 1,Checklists de Preparación
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 📋 CHECKLISTS DE PREPARACIÓN
# MAGIC
# MAGIC ### Setup Técnico (30 min antes)
# MAGIC
# MAGIC ```
# MAGIC ☐ Dashboard "Skills Intelligence · Demo Completa" publicado y cargando
# MAGIC ☐ Genie Space activo (ID: <GENIE_SPACE_ID>) con tablas Gold conectadas
# MAGIC ☐ App Databricks desplegada y respondiendo (https://<your-app-url>)
# MAGIC ☐ SQL Warehouse Serverless (<SQL_WAREHOUSE_ID>) encendido, evitar cold start
# MAGIC ☐ LLM endpoint activo: databricks-meta-llama-3-3-70b-instruct
# MAGIC ☐ Probar preguntas del Copilot: "Top 5 candidatos para ML Engineer", "Skills con Critical Shortage"
# MAGIC ☐ Verificar tab People 360: seleccionar EMP-0001 y confirmar radar + gaps
# MAGIC ☐ Preparar fallback: screenshots de cada tab por si la app tarda
# MAGIC ☐ Navegador: pestañas pre-abiertas en orden de demo
# MAGIC ```
# MAGIC
# MAGIC ### Orden de Pestañas del Navegador (7 actos)
# MAGIC
# MAGIC ```
# MAGIC 1. Esta notebook (guión de referencia, mantener abierta en segundo plano)
# MAGIC 2. App → Command Center, Acto 1: El Problema + Acto 7: Impacto (cierre)
# MAGIC 3. App → Taxonomía, Acto 2: Taxonomía Universal
# MAGIC 4. App → People 360, Acto 3: Perfil 360 + Trust Lens (EMP-0001 pre-seleccionado)
# MAGIC 5. App → Gap Intelligence, Acto 4: Gap Analysis (filtro "Data & AI")
# MAGIC 6. App → Recruiting, Acto 5: Recruiting Match (slider ≥60)
# MAGIC 7. App → AI Copilot, Acto 6: Analytics conversacional
# MAGIC ```
# MAGIC
# MAGIC *Nota: La demo se hace íntegramente dentro de la app. Solo se necesita UNA pestaña del navegador.*
# MAGIC
# MAGIC ### Plan B (si algo falla)
# MAGIC
# MAGIC | Fallo | Fallback |
# MAGIC |-------|----------|
# MAGIC | Genie/Copilot tarda >10s | Decir: "normalmente responde en 3-5 segundos" y mostrar screenshot preparado |
# MAGIC | App no carga | Abrir Dashboard Lakeview directamente + Genie Space en pestaña separada |
# MAGIC | Dashboard sin datos | Verificar warehouse encendido; ejecutar notebook `00_setup_schema_ddl` |
# MAGIC | Radar no renderiza | Refrescar tab People 360; tener screenshot del radar listo |
# MAGIC | Shortlist vacía | Bajar slider de fit score a 40; ampliar filtro de departamento a "Todos" |
# MAGIC
# MAGIC ### Reglas de Oro del Presentador
# MAGIC
# MAGIC 1. **Nunca decir "voy a hacer click"** → Hacer el click y narrar lo que aparece
# MAGIC 2. **Nunca leer datos en voz alta** → Interpretar: "esto significa que…"
# MAGIC 3. **Siempre volver al dolor** → "Antes esto tardaba X. Ahora tarda Y."
# MAGIC 4. **Máximo 2 min por pantalla** → Si alguien pregunta mucho, decir "profundizamos al final"
# MAGIC 5. **El silencio mientras carga es mortal** → Hablar durante transiciones
# MAGIC 6. **Cerrar siempre con acción** → "¿Con qué caso empezamos?"

# COMMAND ----------

# DBTITLE 1,Mapa de Recursos del Proyecto
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 📂 MAPA DE RECURSOS DEL PROYECTO
# MAGIC
# MAGIC ### Ubicación base
# MAGIC `/Workspace/Users/you@example.com/skills_empleados/`
# MAGIC
# MAGIC ### Notebooks (orden de ejecución)
# MAGIC
# MAGIC | # | Notebook | Función |
# MAGIC |---|----------|--------|
# MAGIC | 00 | `00_setup_schema_ddl` | Creación del schema `skills_demo.skills_empleados` + DDL completo |
# MAGIC | 01 | `01_generate_synthetic_cvs` | Generación de 500 CVs sintéticos en 4 idiomas |
# MAGIC | 02 | `02_document_processing` | Parsing PDFs con `ai_parse_document` + `ai_extract` |
# MAGIC | 03 | `03_skill_taxonomy_normalization` | Taxonomía canónica + cascade de normalización |
# MAGIC | 04 | `04_skill_validation_endorsement` | Confidence score con 7 señales |
# MAGIC | 05 | `05_enriched_profile_people` | Perfil 360 + gap analysis + narrativa IA |
# MAGIC | 06 | `06_vacancy_matching_recruiting` | Matching 7D + shortlist explicable |
# MAGIC | 08 | `08_dashboard_designs` | Diseños de visualización Lakeview |
# MAGIC | 09 | `09_knowledge_assistant_design` | Diseño RAG para documentos HR |
# MAGIC | 10 | `10_databricks_app_blueprint` | Blueprint de la app Gradio |
# MAGIC | 00M | `00_MASTER_BLUEPRINT_skills_intelligence` | Índice maestro y arquitectura general |
# MAGIC
# MAGIC ### App desplegada
# MAGIC
# MAGIC ```
# MAGIC Path:     /skills_empleados/skills-intelligence-app/
# MAGIC Entry:    app.py → src/app_builder.py
# MAGIC Modules:  src/ (config, database, queries, services, app_builder, charts, components)
# MAGIC Config:   app.yaml (Genie Space + SQL Warehouse + LLM endpoint)
# MAGIC ```
# MAGIC
# MAGIC ### Recursos clave en Unity Catalog
# MAGIC
# MAGIC | Tipo | Nombre | Descripción |
# MAGIC |------|--------|-------------|
# MAGIC | Schema | `skills_demo.skills_empleados` | Schema principal con todas las tablas |
# MAGIC | Gold tables | `gold_skill_confidence`, `gold_skill_gap`, `gold_internal_mobility`, `gold_recruiting_shortlist`, `gold_employee_profile` | Tablas consumidas por la app |
# MAGIC | Genie Space | `<GENIE_SPACE_ID>` | Analytics conversacional |
# MAGIC | Dashboard | Skills Intelligence · Demo Completa | Dashboard Lakeview unificado |
# MAGIC | SQL Warehouse | `<SQL_WAREHOUSE_ID>` | Serverless, auto-escalado |
# MAGIC
# MAGIC ### Otros recursos
# MAGIC
# MAGIC | Recurso | Descripción |
# MAGIC |---------|-------------|