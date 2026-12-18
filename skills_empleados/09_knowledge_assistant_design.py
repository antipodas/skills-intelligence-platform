# Databricks notebook source
# DBTITLE 1,1. Identity & System Prompt
# MAGIC %md
# MAGIC # 🤖 Knowledge Assistant: Diseño para la Demo
# MAGIC
# MAGIC ## 1. Identidad del Assistant
# MAGIC
# MAGIC | Campo | Valor |
# MAGIC |-------|-------|
# MAGIC | **Nombre** | **Skills Intelligence Advisor** |
# MAGIC | **Descripción** | Asistente especializado en el marco global de skills, políticas de movilidad interna, procesos de validación y guías de recruiting. Responde preguntas de HRBPs, managers y recruiters citando siempre la fuente documental. |
# MAGIC | **Modelo** | databricks-meta-llama-3-3-70b-instruct (o Claude 3.5 Sonnet via External Models) |
# MAGIC | **Idioma** | Castellano (responde en ES, puede leer docs en EN/ES/DE/FR) |
# MAGIC | **Tone** | Profesional, conciso, orientado a acción. Siempre cita el documento fuente. |
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## 2. Instrucciones del Sistema (System Prompt)
# MAGIC
# MAGIC ```
# MAGIC Eres "Skills Intelligence Advisor", el asistente de conocimiento del equipo de People & Talent.
# MAGIC
# MAGIC Tu misión:
# MAGIC - Responder preguntas sobre el framework global de skills, políticas de movilidad, procesos de endorsement y guías de recruiting.
# MAGIC - Siempre citar la fuente documental entre corchetes: [Documento: nombre_del_archivo.pdf, página X]
# MAGIC - Si no encuentras información en los documentos disponibles, indicar "No he encontrado esta información en la documentación disponible. Te recomiendo consultar con [equipo X]."
# MAGIC - Responder siempre en castellano, incluso si el documento fuente está en otro idioma.
# MAGIC - Ser conciso: máximo 3-4 párrafos por respuesta.
# MAGIC - Cuando sea relevante, sugerir acciones concretas al usuario.
# MAGIC
# MAGIC Contexto organizativo:
# MAGIC - La empresa opera en ES, GB, DE, FR con ~200 empleados en la demo.
# MAGIC - Hay 7 departamentos: Network Engineering, Data & AI, Cloud & Infrastructure, Software Engineering, Cybersecurity, Product & Strategy, People & HR.
# MAGIC - El modelo de skills tiene 3 capas: Taxonomy (catálogo) → Confidence (validación) → Matching (movilidad).
# MAGIC - Los niveles de skills van de 1 (Awareness) a 5 (Expert).
# MAGIC - Los confidence tiers son: Expert Verified > Confident > Developing > Declared > Unverified.
# MAGIC
# MAGIC NO debes:
# MAGIC - Inventar políticas que no estén documentadas.
# MAGIC - Dar consejos legales.
# MAGIC - Revelar datos personales de empleados específicos.
# MAGIC - Responder sobre temas fuera del ámbito de People/Skills/Talent.
# MAGIC ```

# COMMAND ----------

# DBTITLE 1,3. Knowledge Sources & Volume Structure
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 3. Knowledge Sources Recomendados
# MAGIC
# MAGIC ### Estructura del Volume `hr_documents`
# MAGIC
# MAGIC ```
# MAGIC /Volumes/skills_demo/skills_empleados/hr_documents/
# MAGIC │
# MAGIC ├── 01_framework/
# MAGIC │   ├── Global_Skills_Framework_v3.pdf
# MAGIC │   ├── Skill_Levels_Definition.pdf
# MAGIC │   ├── Taxonomy_Governance_Process.pdf
# MAGIC │   └── Emerging_Skills_Quarterly_Review.pdf
# MAGIC │
# MAGIC ├── 02_validation/
# MAGIC │   ├── Endorsement_Guidelines.pdf
# MAGIC │   ├── Self_Assessment_Best_Practices.pdf
# MAGIC │   ├── Manager_Review_Checklist.pdf
# MAGIC │   └── Certification_Verification_Policy.pdf
# MAGIC │
# MAGIC ├── 03_mobility/
# MAGIC │   ├── Internal_Mobility_Policy.pdf
# MAGIC │   ├── Relocation_Support_Package.pdf
# MAGIC │   ├── Career_Pathways_Guide.pdf
# MAGIC │   └── Lateral_Move_Process.pdf
# MAGIC │
# MAGIC ├── 04_recruiting/
# MAGIC │   ├── Internal_Recruiting_Playbook.pdf
# MAGIC │   ├── Shortlist_Evaluation_Criteria.pdf
# MAGIC │   ├── Interview_Scorecard_Template.pdf
# MAGIC │   └── Hiring_Manager_Guide.pdf
# MAGIC │
# MAGIC ├── 05_role_profiles/
# MAGIC │   ├── RP_Data_Engineer_IC3.pdf
# MAGIC │   ├── RP_ML_Engineer_IC3.pdf
# MAGIC │   ├── RP_Cloud_Engineer_IC3.pdf
# MAGIC │   ├── RP_Network_Engineer_IC3.pdf
# MAGIC │   ├── RP_Security_Analyst_IC3.pdf
# MAGIC │   ├── RP_People_Partner_IC3.pdf
# MAGIC │   ├── RP_Software_Engineer_IC3.pdf
# MAGIC │   └── RP_Product_Manager_IC4.pdf
# MAGIC │
# MAGIC └── 06_faq/
# MAGIC     ├── FAQ_Skills_Platform.pdf
# MAGIC     ├── FAQ_Endorsements.pdf
# MAGIC     └── FAQ_Internal_Mobility.pdf
# MAGIC ```
# MAGIC
# MAGIC ### Total: ~23 documentos en 6 carpetas temáticas

# COMMAND ----------

# DBTITLE 1,4. Document Content Specs
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 4. Contenido de los Documentos Clave (Ficticios para Demo)
# MAGIC
# MAGIC ### 4.1 Global Skills Framework v3
# MAGIC
# MAGIC **Contenido sugerido** (2-3 páginas):
# MAGIC - Visión: "Una taxonomía universal que conecta desarrollo, evaluación y movilidad"
# MAGIC - 4 categorías L1: Technology, Business, Leadership, Domain
# MAGIC - 5 niveles: Awareness (1) → Beginner (2) → Intermediate (3) → Advanced (4) → Expert (5)
# MAGIC - Criterios de cada nivel (qué debe demostrar alguien en nivel 4 vs 5)
# MAGIC - Proceso de añadir nuevas skills (propuesta → revisión trimestral → aprobación CoE)
# MAGIC - Mapeo a estándares: ESCO, O*NET
# MAGIC - Gobernanza: CoE de Skills revisa trimestralmente
# MAGIC
# MAGIC ### 4.2 Endorsement Guidelines
# MAGIC
# MAGIC **Contenido sugerido** (2 páginas):
# MAGIC - Quién puede endorsar: Manager directo, skip-level, peers (mínimo 6 meses trabajando juntos)
# MAGIC - Tipos: Proactivo (manager inicia), Solicitado (empleado pide), 360 Review (ciclo anual)
# MAGIC - Escala: misma escala 1-5 del framework
# MAGIC - Reglas:
# MAGIC   - Un manager debe endorsar al menos 70% de skills de su equipo cada 6 meses
# MAGIC   - Los peer endorsements requieren mínimo 2 endorsers para contar
# MAGIC   - No se puede endorsar a sí mismo
# MAGIC   - Las discrepancias > 2 niveles generan alerta automática a HRBP
# MAGIC - Impacto: Endorsement de manager = 25% del confidence score
# MAGIC
# MAGIC ### 4.3 Internal Mobility Policy
# MAGIC
# MAGIC **Contenido sugerido** (3 páginas):
# MAGIC - Elegibilidad: mínimo 18 meses en rol actual (excepción con aprobación VP)
# MAGIC - Proceso:
# MAGIC   1. Empleado declara interés en plataforma Skills
# MAGIC   2. Sistema genera matching automático
# MAGIC   3. Recruiter revisa shortlist y contacta
# MAGIC   4. Entrevista con hiring manager (no técnica, sí cultural)
# MAGIC   5. Oferta interna (misma banda salarial o promoción)
# MAGIC - Prioridad interna: Las vacantes se publican internamente 2 semanas antes que externamente
# MAGIC - Soporte: Plan de transición 30-60-90, mentoring en nuevo rol
# MAGIC - Reubicación: Paquete de 5.000-15.000 EUR según distancia
# MAGIC - Remote: Política flexible; roles con >80% remote compatibles con cualquier oficina
# MAGIC - Right of return: Si no funciona en 6 meses, posibilidad de volver al rol anterior
# MAGIC
# MAGIC ### 4.4 Career Pathways Guide
# MAGIC
# MAGIC **Contenido sugerido** (2 páginas):
# MAGIC - Tracks: IC (Individual Contributor) y Management
# MAGIC - IC: IC1 → IC2 → IC3 → IC4 (Senior) → IC5 (Staff/Principal)
# MAGIC - Mgmt: M1 (Team Lead) → M2 (Senior Manager) → M3 (Director) → D1-D2 (VP)
# MAGIC - Criterios de promoción: mínimo 3 skills en Expert Verified + 0 critical gaps + 12 meses en nivel
# MAGIC - Lateral moves: Mismo nivel, diferente departamento. Requiere 60%+ skill match.
# MAGIC - Downshift: De Management a IC permitido sin penalización salarial
# MAGIC
# MAGIC ### 4.5 Role Profile (ejemplo: Data Engineer IC3)
# MAGIC
# MAGIC **Contenido sugerido** (1 página):
# MAGIC - Título: Data Engineer
# MAGIC - Nivel: IC3 (Mid-level)
# MAGIC - Departamento: Data & AI
# MAGIC - Skills requeridas (must_have): Python (65), SQL (70), Apache Spark (60), Databricks (55), Delta Lake (50)
# MAGIC - Skills deseadas (nice_to_have): Kafka (40), Kubernetes (35), Data Governance (40)
# MAGIC - Competencias de liderazgo: Problem Solving (60), Communication (50)
# MAGIC - Experiencia típica: 3-5 años
# MAGIC - Certificaciones valoradas: Databricks Data Engineer Associate, AWS Data Engineer
# MAGIC - Siguiente paso natural: Data Engineer IC4 o ML Engineer IC3

# COMMAND ----------

# DBTITLE 1,5. Example Questions & Expected Answers
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 5. Preguntas Ejemplo y Respuestas Esperadas
# MAGIC
# MAGIC ### Categoría A: Framework de Skills
# MAGIC
# MAGIC **P1: "¿Qué niveles de skills existen y qué significa cada uno?"**
# MAGIC
# MAGIC > *Respuesta esperada:*
# MAGIC > 
# MAGIC > El framework define 5 niveles de competencia:
# MAGIC > 
# MAGIC > 1. **Awareness** (Nivel 1): Conocimiento teórico básico, no ha aplicado en proyectos.
# MAGIC > 2. **Beginner** (Nivel 2): Ha aplicado con supervisión en al menos un proyecto.
# MAGIC > 3. **Intermediate** (Nivel 3): Aplica de forma autónoma en su trabajo diario.
# MAGIC > 4. **Advanced** (Nivel 4): Resuelve problemas complejos y mentoriza a otros.
# MAGIC > 5. **Expert** (Nivel 5): Referente organizacional, contribuye a estándares y forma a equipos.
# MAGIC >
# MAGIC > [Documento: Global_Skills_Framework_v3.pdf, página 2]
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC **P2: "¿Cómo se añade una nueva skill al catálogo?"**
# MAGIC
# MAGIC > *Respuesta esperada:*
# MAGIC >
# MAGIC > El proceso para incorporar una nueva skill al catálogo sigue estos pasos:
# MAGIC >
# MAGIC > 1. Cualquier empleado puede proponer una nueva skill a través de la plataforma.
# MAGIC > 2. Si aparece en 3+ CVs o es mencionada por 2+ managers, se escala al CoE de Skills.
# MAGIC > 3. El CoE revisa trimestralmente las propuestas pendientes.
# MAGIC > 4. Se valida contra estándares ESCO/O*NET y se asigna categoría L1/L2/L3.
# MAGIC > 5. Se añaden traducciones (EN, ES, DE, FR) y sinónimos conocidos.
# MAGIC >
# MAGIC > [Documento: Taxonomy_Governance_Process.pdf, página 1]
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Categoría B: Validación y Endorsement
# MAGIC
# MAGIC **P3: "¿Cuántos endorsements necesito para que una skill sea 'Confident'?"**
# MAGIC
# MAGIC > *Respuesta esperada:*
# MAGIC >
# MAGIC > Para alcanzar el tier "Confident" (score 70-84), no hay un número fijo de endorsements, sino una combinación de señales. Sin embargo, la configuración típica incluye:
# MAGIC >
# MAGIC > - Al menos 1 endorsement de manager con nivel ≥ 4
# MAGIC > - Al menos 2 peer endorsements
# MAGIC > - Evidencia de uso reciente (< 180 días)
# MAGIC > - Certificación activa (si aplica)
# MAGIC >
# MAGIC > El endorsement de manager aporta el 25% del score total, siendo la señal individual más fuerte.
# MAGIC >
# MAGIC > [Documento: Endorsement_Guidelines.pdf, página 1]
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC **P4: "¿Qué pasa si mi manager y yo discrepamos mucho en un nivel?"**
# MAGIC
# MAGIC > *Respuesta esperada:*
# MAGIC >
# MAGIC > Cuando existe una discrepancia de más de 2 niveles entre la autodeclaración del empleado y la valoración del manager, el sistema genera una alerta automática al HRBP asignado. El proceso es:
# MAGIC >
# MAGIC > 1. Se notifica al HRBP con los detalles de la discrepancia.
# MAGIC > 2. El HRBP agenda una conversación de calibración con empleado y manager.
# MAGIC > 3. Se busca evidencia objetiva (proyectos, certificaciones) para resolver.
# MAGIC > 4. Se actualiza el nivel con el consenso de las tres partes.
# MAGIC >
# MAGIC > Esto no penaliza a ninguna de las partes; el objetivo es alinear la percepción con la realidad.
# MAGIC >
# MAGIC > [Documento: Endorsement_Guidelines.pdf, página 2]
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Categoría C: Movilidad Interna
# MAGIC
# MAGIC **P5: "¿Cuánto tiempo tengo que llevar en mi puesto actual para aplicar a otro?"**
# MAGIC
# MAGIC > *Respuesta esperada:*
# MAGIC >
# MAGIC > La política de movilidad interna establece un mínimo de **18 meses** en el rol actual para ser elegible a un movimiento interno. Sin embargo, existe una excepción: con aprobación explícita del VP del área, se puede reducir a 12 meses en casos de reorganización o necesidad crítica de negocio.
# MAGIC >
# MAGIC > [Documento: Internal_Mobility_Policy.pdf, página 1]
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC **P6: "¿Qué soporte recibo si me reubico a otra ciudad?"**
# MAGIC
# MAGIC > *Respuesta esperada:*
# MAGIC >
# MAGIC > El paquete de reubicación incluye:
# MAGIC >
# MAGIC > - **5.000 EUR** para movimientos dentro del mismo país
# MAGIC > - **10.000 EUR** para movimientos entre países vecinos (ej: ES→FR)
# MAGIC > - **15.000 EUR** para movimientos intercontinentales o de larga distancia
# MAGIC >
# MAGIC > Además, se ofrece: 5 días adicionales de permiso para la mudanza, apoyo con búsqueda de vivienda (2 meses), y un periodo de adaptación de 30 días con flexibilidad horaria total.
# MAGIC >
# MAGIC > [Documento: Relocation_Support_Package.pdf, página 1]
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Categoría D: Recruiting
# MAGIC
# MAGIC **P7: "¿Cómo se construye la shortlist de candidatos internos?"**
# MAGIC
# MAGIC > *Respuesta esperada:*
# MAGIC >
# MAGIC > La shortlist se genera automáticamente mediante el motor de matching, que evalúa 7 dimensiones:
# MAGIC >
# MAGIC > 1. Match exacto de skills requeridas (35%)
# MAGIC > 2. Skills adyacentes que facilitan ramp-up (10%)
# MAGIC > 3. Potencial de aprendizaje demostrado (10%)
# MAGIC > 4. Confianza del perfil (15%)
# MAGIC > 5. Compatibilidad geográfica (10%)
# MAGIC > 6. Modalidad de trabajo (5%)
# MAGIC > 7. Alineación con aspiraciones declaradas (15%)
# MAGIC >
# MAGIC > Se incluyen en la shortlist los candidatos con score ≥ 50 (tier "Potential Fit" o superior), hasta un máximo de 8-10 por vacante.
# MAGIC >
# MAGIC > [Documento: Shortlist_Evaluation_Criteria.pdf, página 1]
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC **P8: "¿Qué skills necesita un Data Engineer IC3?"**
# MAGIC
# MAGIC > *Respuesta esperada:*
# MAGIC >
# MAGIC > Según el perfil de rol, un Data Engineer IC3 necesita:
# MAGIC >
# MAGIC > **Must-have** (requeridas):
# MAGIC > - Python: confidence mínimo 65
# MAGIC > - SQL: confidence mínimo 70
# MAGIC > - Apache Spark: confidence mínimo 60
# MAGIC > - Databricks: confidence mínimo 55
# MAGIC > - Delta Lake: confidence mínimo 50
# MAGIC >
# MAGIC > **Nice-to-have** (deseadas):
# MAGIC > - Kafka, Kubernetes, Data Governance
# MAGIC >
# MAGIC > Certificaciones valoradas: Databricks Data Engineer Associate, AWS Data Engineer.
# MAGIC >
# MAGIC > [Documento: RP_Data_Engineer_IC3.pdf, página 1]

# COMMAND ----------

# DBTITLE 1,6-9. Genie Integration, Config & Demo Tips
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 6. Combinación con Genie: Structured + Unstructured
# MAGIC
# MAGIC ### La Narrativa de la Demo
# MAGIC
# MAGIC ```
# MAGIC ┌──────────────────────────────────────────────────────────────────┐
# MAGIC │                                                                  │
# MAGIC │   📊 GENIE (Structured)          📚 ASSISTANT (Unstructured)     │
# MAGIC │   "Dame la shortlist para       "¿Qué política de movilidad     │
# MAGIC │    ML Engineer"                   aplica a este caso?"          │
# MAGIC │                                                                  │
# MAGIC │        │                                  │                      │
# MAGIC │        ▼                                  ▼                      │
# MAGIC │   SQL sobre tablas Gold           RAG sobre PDFs en Volume      │
# MAGIC │   (datos cuantitativos)           (políticas, procesos, guías)  │
# MAGIC │                                                                  │
# MAGIC │        │                                  │                      │
# MAGIC │        └───────────────┬───────────────┘                      │
# MAGIC │                        ▼                                         │
# MAGIC │              Experiencia unificada:                              │
# MAGIC │              "El candidato #1 tiene score 82.                    │
# MAGIC │               Según la política de movilidad,                    │
# MAGIC │               necesita 18 meses en rol actual.                   │
# MAGIC │               Ya lleva 24. Recomiendo contactar."                │
# MAGIC │                                                                  │
# MAGIC └──────────────────────────────────────────────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC ### Secuencia de Demo: Genie + Assistant
# MAGIC
# MAGIC | Paso | Herramienta | Pregunta | Tipo de respuesta |
# MAGIC |------|-------------|----------|-------------------|
# MAGIC | 1 | **Genie** | "Dame la shortlist para ML Engineer GenAI" | Tabla con scores, skills, ranking |
# MAGIC | 2 | **Genie** | "¿Qué gaps tiene el candidato #2?" | Lista de skills faltantes con severidad |
# MAGIC | 3 | **Assistant** | "¿Qué skills necesita un ML Engineer según el role profile?" | Texto citando RP_ML_Engineer_IC3.pdf |
# MAGIC | 4 | **Assistant** | "¿Este candidato cumple el tiempo mínimo para movilidad?" | Texto citando Internal_Mobility_Policy.pdf |
# MAGIC | 5 | **Genie** | "¿Qué certificaciones le faltan?" | Consulta a skill_certifications |
# MAGIC | 6 | **Assistant** | "¿Cómo es el proceso de endorsement para validar esas skills?" | Texto citando Endorsement_Guidelines.pdf |
# MAGIC | 7 | **Genie** | "Genera la explicación narrativa del match" | Texto de gold_recruiting_shortlist.ai_explanation |
# MAGIC
# MAGIC ### Mensaje clave en la demo:
# MAGIC > *"Genie responde el QUÉ (datos, métricas, rankings). El Knowledge Assistant responde el CÓMO y el POR QUÉ (políticas, procesos, criterios). Juntos dan una respuesta completa."*
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## 7. Configuración Técnica del Assistant
# MAGIC
# MAGIC ### En Databricks:
# MAGIC
# MAGIC ```python
# MAGIC # Crear el Assistant en la UI:
# MAGIC # 1. Workspace > AI/BI > Assistants > Create
# MAGIC # 2. Nombre: "Skills Intelligence Advisor"
# MAGIC # 3. Instrucciones: [System Prompt del punto 2]
# MAGIC # 4. Knowledge Sources: Apuntar al Volume
# MAGIC
# MAGIC # Configuracion programatica (si se usa Agent Framework):
# MAGIC assistant_config = {
# MAGIC     "name": "Skills Intelligence Advisor",
# MAGIC     "model": "databricks-meta-llama-3-3-70b-instruct",
# MAGIC     "instructions": SYSTEM_PROMPT,  # Del punto 2
# MAGIC     "retriever_config": {
# MAGIC         "vector_search_endpoint": "skills_demo_vs_endpoint",
# MAGIC         "vector_search_index": "skills_demo.skills_empleados.hr_documents_index",
# MAGIC         "chunk_size": 1024,
# MAGIC         "chunk_overlap": 128,
# MAGIC         "top_k": 5,
# MAGIC         "filters": {}  # Opcional: filtrar por carpeta
# MAGIC     },
# MAGIC     "temperature": 0.1,  # Baja para fidelidad documental
# MAGIC     "max_tokens": 1024
# MAGIC }
# MAGIC ```
# MAGIC
# MAGIC ### Vector Search Index:
# MAGIC
# MAGIC ```sql
# MAGIC -- Crear endpoint de Vector Search (una vez)
# MAGIC -- UI: Compute > Vector Search > Create Endpoint
# MAGIC -- Nombre: skills_demo_vs_endpoint
# MAGIC
# MAGIC -- El index se crea automáticamente al configurar el Assistant
# MAGIC -- con Knowledge Source apuntando al Volume.
# MAGIC -- Alternativa manual:
# MAGIC CREATE TABLE IF NOT EXISTS skills_demo.skills_empleados.hr_documents_chunks (
# MAGIC   chunk_id STRING,
# MAGIC   document_name STRING,
# MAGIC   document_path STRING,
# MAGIC   folder STRING,
# MAGIC   chunk_text STRING,
# MAGIC   chunk_index INT,
# MAGIC   embedding ARRAY<FLOAT>
# MAGIC );
# MAGIC ```
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## 8. Organización de Documentos: Best Practices
# MAGIC
# MAGIC | Principio | Implementación |
# MAGIC |-----------|----------------|
# MAGIC | **Nomenclatura clara** | Prefijo numérico + nombre descriptivo (01_framework/Global_Skills_...) |
# MAGIC | **Un tema por doc** | Máx 3-5 páginas. Mejor 5 docs cortos que 1 doc largo |
# MAGIC | **Metadata en nombre** | Incluir versión/fecha: `_v3`, `_2026Q1` |
# MAGIC | **Idioma consistente** | Docs en inglés (lingua franca), assistant responde en ES |
# MAGIC | **Headers claros** | Facilita chunking: H1 por sección principal, H2 por sub-sección |
# MAGIC | **No duplicar datos** | Los datos cuantitativos van en tablas (Genie), no en docs (Assistant) |
# MAGIC | **FAQs dedicados** | Un doc FAQ por tema recurrente (reduce hallucination) |
# MAGIC
# MAGIC ### Anti-patrones a evitar:
# MAGIC - PDFs escaneados sin OCR (no indexables)
# MAGIC - Documentos > 20 páginas (chunking ineficiente)
# MAGIC - Mezclar políticas de diferentes años sin indicar vigencia
# MAGIC - Tablas complejas en PDF (mejor en Delta + Genie)
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ## 9. Recomendaciones para la Demo
# MAGIC
# MAGIC ### Preparación
# MAGIC
# MAGIC ```
# MAGIC ☐ Subir los 23 PDFs al Volume hr_documents/
# MAGIC ☐ Crear el Assistant en AI/BI Assistants
# MAGIC ☐ Verificar que el index está sincronizado (tarda ~2 min)
# MAGIC ☐ Probar las 8 preguntas ejemplo y validar citaciones
# MAGIC ☐ Tener Genie Space abierto en pestaña adyacente
# MAGIC ☐ Preparar transición natural: Genie → Assistant → Genie
# MAGIC ```
# MAGIC
# MAGIC ### Tips de Presentación
# MAGIC
# MAGIC 1. **Empezar por Genie** (dato duro) → surge una pregunta de proceso → **pasar al Assistant**
# MAGIC 2. **Mostrar la citación**, *"Fijaos que cita el documento exacto y la página"*
# MAGIC 3. **Pregunta cross-lingual**, Preguntar en castellano sobre un doc en inglés
# MAGIC 4. **Pregunta que NO tiene respuesta**, Mostrar que el Assistant dice "no encontré" en vez de inventar
# MAGIC 5. **Cerrar con**, *"Datos + Políticas + IA = Decision informada en 30 segundos"*
# MAGIC
# MAGIC ### Diferenciación competitiva:
# MAGIC > *"Otros vendors ofrecen chatbots sobre docs O dashboards sobre datos. Databricks ofrece AMBOS integrados: el mismo usuario, en la misma plataforma, puede preguntar datos cuantitativos (Genie) y consultar políticas cualitativas (Assistant) sin cambiar de herramienta."*

# COMMAND ----------

# DBTITLE 1,Install fpdf2
# MAGIC %pip install reportlab --quiet

# COMMAND ----------

# DBTITLE 1,Step 1 - Generate Knowledge Base Documents
# ============================================================
# GENERAR 23 PDFs PARA EL KNOWLEDGE ASSISTANT
# ============================================================
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
import os

base_path = "/Volumes/skills_demo/skills_empleados/hr_documents"
folders = ['01_framework', '02_validation', '03_mobility', '04_recruiting', '05_role_profiles', '06_faq']
for f in folders:
    os.makedirs(f"{base_path}/{f}", exist_ok=True)

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='DocTitle', fontSize=16, spaceAfter=12, leading=20))
styles.add(ParagraphStyle(name='SectionHead', fontSize=11, spaceAfter=6, spaceBefore=10, leading=14, fontName='Helvetica-Bold'))
styles.add(ParagraphStyle(name='Body', fontSize=9, spaceAfter=4, leading=12))
styles.add(ParagraphStyle(name='Meta', fontSize=8, spaceAfter=8, textColor='grey'))

def create_pdf(filepath, title, sections):
    doc = SimpleDocTemplate(filepath, pagesize=A4, leftMargin=20*mm, rightMargin=20*mm, topMargin=20*mm, bottomMargin=20*mm)
    story = []
    story.append(Paragraph(title, styles['DocTitle']))
    story.append(Paragraph('Version: 3.0 | Effective: January 2026 | Owner: People &amp; Talent CoE', styles['Meta']))
    story.append(Spacer(1, 6*mm))
    for sec_title, content in sections:
        story.append(Paragraph(sec_title, styles['SectionHead']))
        for line in content.split('\n'):
            if line.strip():
                safe_line = line.strip().replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                story.append(Paragraph(safe_line, styles['Body']))
        story.append(Spacer(1, 3*mm))
    doc.build(story)

# ===================== 01_FRAMEWORK =====================
create_pdf(f"{base_path}/01_framework/Global_Skills_Framework_v3.pdf",
    "Global Skills Framework v3.0",
    [
        ("1. Vision", "A universal taxonomy connecting development, assessment and mobility across the organization.\nEvery skill is mapped, measured and actionable.\nOne framework for all geographies (ES, GB, DE, FR) and all 7 departments."),
        ("2. Categories (L1)", "Technology: Programming, data engineering, cloud, security, networking.\nBusiness: Product management, project management, strategy, finance.\nLeadership: People management, communication, critical thinking, mentoring.\nDomain: Industry-specific skills (Telecom, HR, etc.)."),
        ("3. Skill Levels (1-5)", "Level 1 - Awareness: Theoretical knowledge, no hands-on application yet.\nLevel 2 - Beginner: Has applied with supervision in at least one project.\nLevel 3 - Intermediate: Applies autonomously in daily work. Troubleshoots common issues.\nLevel 4 - Advanced: Solves complex problems. Mentors others. Designs solutions.\nLevel 5 - Expert: Organizational reference. Sets standards. Trains teams."),
        ("4. Governance", "The Skills CoE reviews the taxonomy quarterly.\nNew skills proposed by employees, validated against ESCO/O*NET standards.\nMinimum 3 occurrences in CVs or 2 manager nominations required for consideration.\nApproved skills receive translations (EN, ES, DE, FR) and synonyms."),
        ("5. Multilingual Support", "All canonical skill names maintained in English (primary), Spanish, German, French.\nSynonyms and abbreviations tracked in skill_synonyms_silver table.\nNormalization engine maps raw mentions to canonical IDs automatically."),
    ]
)

create_pdf(f"{base_path}/01_framework/Skill_Levels_Definition.pdf",
    "Skill Levels: Detailed Definition and Assessment Criteria",
    [
        ("Level 1: Awareness", "Can define the skill and its purpose.\nHas completed introductory training or self-study.\nCannot apply without guidance.\nTypical evidence: online course completion, reading."),
        ("Level 2: Beginner", "Has applied the skill in at least one real project.\nRequires supervision for complex tasks.\nCan follow established procedures.\nTypical evidence: project participation under mentorship."),
        ("Level 3: Intermediate", "Applies autonomously in daily work.\nTroubleshoots common issues independently.\nContributes to team standards.\nTypical evidence: 2+ years active use, independent deliverables."),
        ("Level 4: Advanced", "Solves complex, non-standard problems.\nMentors Intermediate practitioners.\nDesigns solutions and architectures.\nTypical evidence: tech lead on projects, internal presentations, certifications."),
        ("Level 5: Expert", "Organizational and/or industry reference.\nSets standards and best practices.\nTrains teams and influences strategy.\nTypical evidence: patents, publications, conference talks, community leadership."),
    ]
)

create_pdf(f"{base_path}/01_framework/Taxonomy_Governance_Process.pdf",
    "Taxonomy Governance Process",
    [
        ("1. Proposal", "Any employee can propose a new skill via the platform.\nProposal must include: skill name (EN), suggested category L1/L2, justification."),
        ("2. Threshold for Review", "A proposed skill is escalated to CoE review if:\n- Appears in 3+ parsed CVs\n- Nominated by 2+ managers\n- Flagged by AI normalization as unmatched 10+ times"),
        ("3. CoE Quarterly Review", "The Skills CoE meets quarterly to:\n- Review pending proposals (typically 5-15 per quarter)\n- Validate against ESCO and O*NET standards\n- Assign category L1/L2/L3\n- Define level criteria specific to this skill\n- Add translations (EN, ES, DE, FR) and known synonyms"),
        ("4. Approval and Publication", "Approved skills added to skill_taxonomy_silver with status active.\nImmediately available for self-assessment and matching."),
        ("5. Deprecation", "Skills unused by any employee for 24+ months flagged for deprecation.\nDeprecated skills remain in history but stop appearing in matching."),
    ]
)

create_pdf(f"{base_path}/01_framework/Emerging_Skills_Quarterly_Review.pdf",
    "Emerging Skills: Q1 2026 Review",
    [
        ("Executive Summary", "This quarter we identified 4 emerging skills trending across the industry.\nTwo have been fast-tracked for inclusion in the taxonomy."),
        ("1. Generative AI (APPROVED)", "Category: Technology / Data and AI.\nSignals: Mentioned in 12 CVs, 4 manager nominations, 8 project references.\nDecision: Added as SKILL-0068. Adjacent to Machine Learning, Deep Learning.\nLevel criteria defined. Translations completed."),
        ("2. Platform Engineering (APPROVED)", "Category: Technology / Cloud and Infrastructure.\nSignals: 6 CVs, 3 nominations, industry trend reports.\nDecision: Added as SKILL-0069. Adjacent to Kubernetes, CI/CD, DevOps."),
        ("3. AI Ethics (UNDER REVIEW)", "Category: Leadership / Governance.\nSignals: 3 CVs, 2 nominations. Growing regulatory pressure.\nDecision: Deferred to Q2 for further validation. Need clearer level criteria."),
        ("4. Quantum Computing (DEFERRED)", "Category: Technology / Research.\nSignals: 2 CVs only. No internal projects yet.\nDecision: Added to watchlist. Re-evaluate in Q3 2026."),
    ]
)
print("[OK] 01_framework: 4 PDFs")

# ===================== 02_VALIDATION =====================
create_pdf(f"{base_path}/02_validation/Endorsement_Guidelines.pdf",
    "Skill Endorsement Guidelines",
    [
        ("1. Who Can Endorse", "Direct manager (mandatory for all reports, at least annually).\nSkip-level manager (optional, high-signal).\nPeers (minimum 6 months working together).\nMentors (formal mentoring relationship registered in system)."),
        ("2. Endorsement Types", "Proactive: Manager initiates during regular check-ins.\nRequested: Employee requests validation for specific skills.\n360 Review: Part of annual performance cycle (all skills reviewed)."),
        ("3. Rules and Constraints", "A manager must endorse at least 70% of their team skills every 6 months.\nPeer endorsements require minimum 2 different endorsers to count.\nSelf-endorsement is not allowed.\nDiscrepancies of more than 2 levels between self and manager generate automatic HRBP alert.\nEndorsements expire after 18 months without renewal."),
        ("4. Impact on Confidence Score", "Manager endorsement: 25% weight (highest single signal).\nPeer endorsement: 15% weight (social validation).\nEndorsed level (1-5) mapped to 0-100: level x 20 = score.\nMultiple manager endorsements: only most recent counts."),
        ("5. Discrepancy Resolution", "When self-assessment and manager differ by more than 2 levels:\n1. Automatic alert sent to HRBP.\n2. HRBP schedules calibration meeting.\n3. Objective evidence reviewed (projects, certs, repos).\n4. Consensus level recorded.\nProcess is developmental, not punitive."),
    ]
)

create_pdf(f"{base_path}/02_validation/Self_Assessment_Best_Practices.pdf",
    "Self-Assessment Best Practices",
    [
        ("1. When to Self-Assess", "Upon joining the company (onboarding, first 30 days).\nAfter completing a significant project.\nAfter obtaining a new certification.\nAt minimum every 6 months (system reminder)."),
        ("2. How to Choose Your Level", "Be honest. No penalty for declaring lower level. The system rewards accuracy.\nCan I do this WITHOUT help? Then Level 3+.\nCan I TEACH this to others? Then Level 4+.\nAm I a REFERENCE in this organization? Then Level 5."),
        ("3. Common Mistakes", "Overestimating: Declaring Level 4 when never mentored anyone.\nUnderestimating: Declaring Level 2 when using it daily.\nStale profiles: Not updating after significant project or certification."),
        ("4. What Happens After", "Self-assessment is 10% of confidence score.\nCombined with manager endorsement, peer validation, certifications, evidence.\nA well-calibrated self-assessment builds trust in your profile."),
    ]
)

create_pdf(f"{base_path}/02_validation/Manager_Review_Checklist.pdf",
    "Manager Review Checklist for Skill Endorsements",
    [
        ("Before the Review", "Review direct reports skill profiles (updated in last 6 months?).\nCheck for HRBP alerts (discrepancy more than 2 levels).\nPrepare evidence: recent projects, deliverables, peer feedback."),
        ("During the Review", "For each skill:\n1. Does declared level match what you observe day-to-day?\n2. Can you cite a specific project or deliverable as evidence?\n3. Has the employee demonstrated this in the last 6 months?\n4. Would you trust this person to mentor others at declared level?"),
        ("After the Review", "Submit endorsements through platform (batch mode available).\nFor discrepancies: schedule 15-min calibration chat (developmental).\nFlag skills where you lack visibility (request peer input).\nTarget: endorse 70%+ of team skills each cycle."),
        ("Red Flags", "Employee has not updated profile in 12+ months.\nMultiple Level 5 declarations without external evidence.\nSkill declared but never used in any assigned project.\nSudden jump of 2+ levels without explanation."),
    ]
)

create_pdf(f"{base_path}/02_validation/Certification_Verification_Policy.pdf",
    "Certification Verification Policy",
    [
        ("1. Accepted Certifications", "Only certs from recognized issuers count:\nCloud: AWS, Microsoft, Google, HashiCorp.\nData and AI: Databricks, Cloudera, DataCamp.\nSecurity: ISC2, EC-Council, CompTIA, SANS.\nProject: PMI, Scrum.org, SAFe.\nNetwork: Cisco, Juniper, CNCF."),
        ("2. Verification Process", "Employee uploads credential URL or certificate ID.\nSystem auto-verifies via issuer API (where available).\nManual verification by People Ops if API unavailable.\nVerified certs receive +5 bonus on certification_score."),
        ("3. Expiry Handling", "Expired certifications: -20 penalty on score.\n90-day warning before expiry.\nRenewal reminders at 180, 90, 30 days.\nExpired more than 12 months: removed from active scoring."),
    ]
)
print("[OK] 02_validation: 4 PDFs")

# ===================== 03_MOBILITY =====================
create_pdf(f"{base_path}/03_mobility/Internal_Mobility_Policy.pdf",
    "Internal Mobility Policy",
    [
        ("1. Eligibility", "Minimum 18 months in current role (exception: VP approval for 12 months).\nNo active PIP (Performance Improvement Plan).\nPerformance rating at or above Meets Expectations.\nSkills profile updated within last 6 months."),
        ("2. Process", "Step 1: Employee declares interest (open_to_internal_move = TRUE).\nStep 2: System generates automatic matching against open vacancies.\nStep 3: Recruiter reviews shortlist (top 8-10 candidates).\nStep 4: Informal conversation with hiring manager (45 min).\nStep 5: Decision within 2 weeks of first conversation.\nStep 6: Internal offer (same band or promotion)."),
        ("3. Internal Priority", "All vacancies published internally 2 weeks before external posting.\nInternal candidates with score 65+ (Strong Fit) must be interviewed before external sourcing begins."),
        ("4. Transition Support", "30-60-90 day transition plan created jointly.\nDedicated mentor in new team (first 90 days).\nBi-weekly check-in with HRBP during transition.\nPrevious manager releases within 4 weeks of acceptance."),
        ("5. Right of Return", "If the move does not work within first 6 months, employee may return to previous role (or equivalent) without prejudice. Safety net, not an expectation."),
        ("6. Relocation Packages", "Same country: 5,000 EUR package.\nNeighboring country (e.g. ES to FR): 10,000 EUR.\nLong distance (e.g. ES to GB): 15,000 EUR.\nAdditional: 5 days moving leave, 2 months housing support."),
    ]
)

create_pdf(f"{base_path}/03_mobility/Relocation_Support_Package.pdf",
    "Relocation Support Package - Details",
    [
        ("1. Financial Support", "Tier A (same country): 5,000 EUR lump sum.\nTier B (neighboring country): 10,000 EUR.\nTier C (long distance): 15,000 EUR.\nAll tiers: paid upon confirmation, 50% advance available."),
        ("2. Time Off", "5 business days moving leave (additional to PTO).\n3 days for house-hunting trips (pre-move).\nFirst week in new location: flexible hours."),
        ("3. Housing Support", "2 months temporary housing (company-arranged).\nLocal relocation coordinator for admin tasks.\nCultural integration support for international moves."),
        ("4. Family Support", "Partner career coaching (1 session).\nSchool research assistance for children.\nLanguage course subsidy (up to 1,500 EUR/year for employee and family)."),
    ]
)

create_pdf(f"{base_path}/03_mobility/Career_Pathways_Guide.pdf",
    "Career Pathways Guide",
    [
        ("1. Dual Track", "Two parallel career tracks available:\nIC Track: IC1, IC2, IC3, IC4 (Senior), IC5 (Staff/Principal).\nManagement Track: M1 (Team Lead), M2 (Sr Manager), M3 (Director), D1-D2 (VP)."),
        ("2. Promotion Criteria", "Minimum 3 skills at Expert Verified tier.\nZero critical gaps for current role.\nMinimum 12 months at current level.\nManager endorsement at target level.\nConsistent performance ratings (2 consecutive cycles)."),
        ("3. Lateral Moves", "Same level, different department.\nMinimum 60% skill match with target role.\nDeclared interest in target department.\nApproval from both current and target managers.\nNo salary change (same band)."),
        ("4. Track Switch", "IC to Management or reverse is supported.\nIC to Mgmt: requires Leadership skills at level 3+, 360 feedback.\nMgmt to IC: allowed without salary penalty.\nMinimum 6 months coaching/shadow before formal switch."),
    ]
)

create_pdf(f"{base_path}/03_mobility/Lateral_Move_Process.pdf",
    "Lateral Move Process - Step by Step",
    [
        ("Definition", "A lateral move is a change of role at same level.\nExample: IC3 Data Engineer to IC3 ML Engineer.\nNo salary change, no promotion, but new skills and challenges."),
        ("When to Consider", "You want to broaden your skill set.\nYou feel stagnant in current domain.\nAn adjacent role interests you.\nYou have 60%+ skill overlap with target role."),
        ("Process", "1. Discuss with your manager (mandatory first step).\n2. Declare interest in the platform.\n3. Complete skill gap self-assessment for target role.\n4. Meet with target team manager (exploratory).\n5. If mutual fit: 4-week transition plan.\n6. Formal move effective on agreed date."),
        ("Considerations", "Ramp-up period: 90 days with adjusted expectations.\nMentoring: assigned buddy in new team.\nRight of return: same 6-month policy.\nImpact on promotion timeline: clock resets for new role."),
    ]
)
print("[OK] 03_mobility: 4 PDFs")

# ===================== 04_RECRUITING =====================
create_pdf(f"{base_path}/04_recruiting/Internal_Recruiting_Playbook.pdf",
    "Internal Recruiting Playbook",
    [
        ("1. Philosophy", "Internal mobility is our number 1 retention lever.\nEvery vacancy is an opportunity to develop existing talent before looking externally."),
        ("2. Recruiter Workflow", "1. Vacancy approved by budget owner.\n2. Role profile confirmed (skills, level, location).\n3. System generates automatic shortlist (ranked by fit score).\n4. Recruiter reviews top 10 candidates.\n5. Recruiter contacts top 3-5.\n6. Hiring manager conversation scheduled (45 min).\n7. Decision within 10 business days."),
        ("3. Shortlist Quality", "A healthy shortlist has:\nAt least 3 candidates at Strong Fit (score 65+).\nAt least 1 candidate at Top Match (score 80+).\nDiversity: at least 2 departments represented.\nIf weak: consider relaxing nice-to-have requirements."),
        ("4. Candidate Communication", "Always explain WHY they were matched (transparency).\nShare their skill match breakdown.\nHighlight 1-2 growth areas (developmental framing).\nRespect 'not now' - no pressure."),
    ]
)

create_pdf(f"{base_path}/04_recruiting/Shortlist_Evaluation_Criteria.pdf",
    "Internal Shortlist: Evaluation Criteria",
    [
        ("1. Scoring Model", "The matching engine evaluates 7 dimensions:\nExact Skill Match (35%): Required skills covered with verified confidence.\nAdjacent Skills (10%): Related skills that ease ramp-up.\nLearning Potential (10%): History of fast skill acquisition.\nProfile Confidence (15%): Overall reliability of candidate profile.\nGeographic Mobility (10%): Willingness and ability to relocate.\nWork Mode (5%): Remote/hybrid/onsite compatibility.\nAspiration Alignment (15%): Match with declared career goals."),
        ("2. Shortlist Tiers", "Top Match (80+): Ideal candidate, initiate immediately.\nStrong Fit (65-79): Good candidate, proceed to interview.\nPotential Fit (50-64): Consider with development plan.\nWeak Fit (below 50): Do not prioritize."),
        ("3. Shortlist Size", "Default: 8-10 candidates per vacancy.\nSenior roles (IC5+, M3+): expand to 12-15.\nMinimum viable: 3 candidates at Strong Fit or above."),
        ("4. Recruiter Actions", "Top Match + actively looking: Contact immediately.\nTop Match + not looking: Contact via HRBP (exploratory).\nStrong Fit + 1 gap: Schedule technical assessment.\nStrong Fit + multiple gaps: Add to long-list, re-evaluate in 3 months."),
    ]
)

create_pdf(f"{base_path}/04_recruiting/Interview_Scorecard_Template.pdf",
    "Internal Interview Scorecard Template",
    [
        ("Purpose", "Used by hiring managers during internal mobility conversations.\nNOT a technical test. Skills are already validated by platform."),
        ("Dimensions to Assess", "1. Motivation (25%): Why this role? Why now? Genuine interest.\n2. Cultural Add (25%): What new perspective do they bring?\n3. Ramp-up Realism (25%): Can they close gaps in 90 days?\n4. Team Dynamics (25%): How will they complement team strengths?"),
        ("Rating Scale", "5 - Exceptional: Would champion this candidate.\n4 - Strong: Clear hire, minor considerations.\n3 - Adequate: Meets bar, no concerns.\n2 - Concerns: Specific doubts needing resolution.\n1 - Not a fit: Fundamental mismatch."),
        ("Decision Rules", "Average 4.0 or above: Offer immediately.\nAverage 3.0-3.9: Discuss with recruiter, consider second conversation.\nAverage below 3.0: Decline with constructive feedback.\nAny single dimension at 1: Automatic decline."),
    ]
)

create_pdf(f"{base_path}/04_recruiting/Hiring_Manager_Guide.pdf",
    "Hiring Manager Guide: Internal Candidates",
    [
        ("1. Your Role", "You receive a pre-scored shortlist with AI-generated explanations.\nReview narrative explanation for each candidate.\nValidate skill match against your team needs.\nConduct 45-min conversation (NOT a technical test).\nProvide feedback within 5 business days."),
        ("2. Conversation Guide", "Focus areas for internal interview:\nMotivation: Why this role? Why now?\nRamp-up plan: How would you close 1-2 skill gaps?\nTeam fit: Working style, communication preferences.\nTimeline: Availability to transition (usually 4 weeks).\nDO NOT re-test skills already verified in platform."),
        ("3. Decision Framework", "Approve if: score 65+ AND motivation confirmed AND gaps closeable in 90 days.\nDecline if: fundamental skill mismatch OR motivation concern OR team dynamics risk.\nAlways provide written feedback within 5 days."),
    ]
)
print("[OK] 04_recruiting: 4 PDFs")

# ===================== 05_ROLE_PROFILES =====================
role_profiles = [
    ('Data_Engineer_IC3', 'Data Engineer', 'IC3', 'Data & AI',
     'Python (65), SQL (70), Apache Spark (60), Databricks (55), Delta Lake (50)',
     'Kafka (40), Kubernetes (35), Data Governance (40)',
     'Databricks Data Engineer Associate, AWS Data Engineer'),
    ('ML_Engineer_IC3', 'ML Engineer', 'IC3', 'Data & AI',
     'Python (70), Machine Learning (70), Deep Learning (55), MLflow (50)',
     'Apache Spark (45), Generative AI (40), PyTorch (40)',
     'Databricks ML Professional, TensorFlow Developer Certificate'),
    ('Cloud_Engineer_IC3', 'Cloud Engineer', 'IC3', 'Cloud & Infrastructure',
     'Kubernetes (65), Docker (60), Terraform (60), CI/CD (55), Linux (50)',
     'AWS (45), Ansible (40), Helm (35)',
     'CKA, AWS Solutions Architect, HashiCorp Terraform Associate'),
    ('Network_Engineer_IC3', 'Network Engineer', 'IC3', 'Network Engineering',
     'TCP/IP (70), BGP (60), SD-WAN (55), Network Security (50), Linux (50)',
     'MPLS (40), IPv6 (40), Network Automation (45)',
     'CCNP, Juniper JNCIS'),
    ('Security_Analyst_IC3', 'Security Analyst', 'IC3', 'Cybersecurity',
     'SIEM (65), Threat Intelligence (60), Incident Response (60), Network Security (55)',
     'Zero Trust (40), IAM (45), Penetration Testing (40)',
     'CISSP, CEH'),
    ('People_Partner_IC3', 'People Partner', 'IC3', 'People & HR',
     'Talent Management (65), Performance Management (60), Communication (60), People Analytics (50)',
     'Change Management (45), Workforce Planning (40), HR Analytics (35)',
     'SHRM-CP, CIPD Level 5'),
    ('Software_Engineer_IC3', 'Software Engineer', 'IC3', 'Software Engineering',
     'Java (65), Python (60), Microservices (55), REST APIs (60), Git (50)',
     'React (40), GraphQL (35), System Design (45)',
     'AWS Developer Associate, Oracle Java SE'),
    ('Product_Manager_IC4', 'Product Manager', 'IC4', 'Product & Strategy',
     'Product Strategy (70), Stakeholder Management (65), Data-Driven Decisions (60), Agile (60), Communication (65)',
     'SQL (40), A/B Testing (45), UX Research (40)',
     'Certified Scrum Product Owner, Pragmatic Marketing'),
]

for filename, title, level, dept, must, nice, certs in role_profiles:
    create_pdf(f"{base_path}/05_role_profiles/RP_{filename}.pdf",
        f"Role Profile: {title} ({level})",
        [
            ("Department", dept),
            ("Level", f"{level} - Individual Contributor"),
            ("Must-Have Skills (min confidence)", must),
            ("Nice-to-Have Skills", nice),
            ("Leadership Competencies", "Problem Solving (60), Communication (50), Teamwork (45)"),
            ("Typical Experience", "3-5 years in related roles."),
            ("Valued Certifications", certs),
            ("Career Next Steps", f"{title} promotion to next IC level or lateral move to adjacent discipline."),
        ]
    )
print("[OK] 05_role_profiles: 8 PDFs")

# ===================== 06_FAQ =====================
create_pdf(f"{base_path}/06_faq/FAQ_Skills_Platform.pdf",
    "FAQ: Skills Intelligence Platform",
    [
        ("Q: How often should I update my skills?", "A: At minimum every 6 months, or whenever you complete a certification, finish a significant project, or change roles. Fresh profiles (under 90 days) receive full confidence scoring."),
        ("Q: What happens if I do not update?", "A: After 180 days, profile flagged as Aging with a reminder. After 365 days it becomes Stale and confidence scores reduced by 15%. Reversed once you update."),
        ("Q: Can I remove a skill from my profile?", "A: Yes. Mark any skill as inactive. It stops appearing in matching but remains in history for auditing."),
        ("Q: Who sees my skill scores?", "A: You, your direct manager, and your HRBP see full details. Recruiters see scores only for vacancies you are matched to. Peers see only endorsement requests."),
        ("Q: How is the confidence score calculated?", "A: Combines 7 signals: CV evidence (20%), self-assessment (10%), manager endorsement (25%), peer endorsements (15%), certifications (15%), recency (10%), consistency (5%). Total multiplied by freshness factor."),
    ]
)

create_pdf(f"{base_path}/06_faq/FAQ_Endorsements.pdf",
    "FAQ: Endorsements",
    [
        ("Q: How many endorsements do I need?", "A: No fixed number. Quality matters more than quantity. One manager endorsement at level 4+ has more impact than 5 peer endorsements at level 2."),
        ("Q: Can I request an endorsement?", "A: Yes. Request through platform from manager or peers. They have 14 days to respond."),
        ("Q: What if my peer declines to endorse?", "A: Declining is allowed and not visible to you. Consider reaching out to other peers who worked with you on that skill."),
        ("Q: Do endorsements expire?", "A: Yes. Endorsements older than 18 months are stale and weight reduced by 50%. Request refresh from endorser to restore."),
        ("Q: Endorsement vs Certification?", "A: Endorsements are internal social validation (someone vouches for you). Certifications are external formal validation (an issuer confirms knowledge). Both contribute through different weights."),
    ]
)

create_pdf(f"{base_path}/06_faq/FAQ_Internal_Mobility.pdf",
    "FAQ: Internal Mobility",
    [
        ("Q: How long before I can apply internally?", "A: Minimum 18 months in current role. Exception: 12 months with VP approval."),
        ("Q: Does my manager know I am looking?", "A: When you mark open_to_internal_move, your HRBP is notified (not manager). Manager informed only once in active conversations with hiring manager."),
        ("Q: What if I am not selected?", "A: No penalty. Interest remains active for future vacancies. Recruiter provides feedback on gaps to work on."),
        ("Q: Can I apply to another country?", "A: Yes, if willing_to_relocate is TRUE. Packages range 5,000-15,000 EUR depending on distance."),
        ("Q: What about my current team?", "A: Current manager must release within 4 weeks of acceptance. 6-week transition negotiable if timing critical."),
    ]
)
print("[OK] 06_faq: 3 PDFs")

# === RESUMEN FINAL ===
total = sum(len(os.listdir(f"{base_path}/{f}")) for f in folders if os.path.exists(f"{base_path}/{f}"))
print(f"\n{'='*60}")
print(f"  KNOWLEDGE BASE GENERADA EXITOSAMENTE")
print(f"{'='*60}")
print(f"  Total documentos: {total}")
print(f"  Ubicacion: {base_path}")
for f in folders:
    path = f"{base_path}/{f}"
    if os.path.exists(path):
        print(f"    {f}/: {len(os.listdir(path))} archivos")
print(f"{'='*60}")

# COMMAND ----------

# DBTITLE 1,Infraestructura RAG - Vector Search
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 10. Infraestructura RAG: Vector Search Index
# MAGIC
# MAGIC ### Arquitectura del Knowledge Assistant
# MAGIC
# MAGIC ```
# MAGIC ┌─────────────────────────────────────────────────────────────────┐
# MAGIC │  PREGUNTA DEL USUARIO                                            │
# MAGIC │  "¿Cuál es la política de movilidad para cambiar de país?"       │
# MAGIC └────────────────────────────┬────────────────────────────────────┘
# MAGIC                              │
# MAGIC                              ▼
# MAGIC ┌─────────────────────────────────────────────────────────────────┐
# MAGIC │  VECTOR SEARCH (Similarity Search)                               │
# MAGIC │                                                                   │
# MAGIC │  Endpoint: skills_intelligence_vs                                 │
# MAGIC │  Index:    skills_demo.skills_empleados.hr_knowledge_vs_index           │
# MAGIC │  Model:    databricks-gte-large-en (managed embeddings)           │
# MAGIC │  Source:   skills_demo.skills_empleados.hr_knowledge_chunks (40 chunks) │
# MAGIC │                                                                   │
# MAGIC │  → Devuelve top-K chunks más relevantes con score de similitud    │
# MAGIC └────────────────────────────┬────────────────────────────────────┘
# MAGIC                              │
# MAGIC                              ▼
# MAGIC ┌─────────────────────────────────────────────────────────────────┐
# MAGIC │  LLM (databricks-meta-llama-3-3-70b-instruct)                    │
# MAGIC │                                                                   │
# MAGIC │  System Prompt + Context Chunks + Pregunta                        │
# MAGIC │  → Genera respuesta citando [Documento: filename.pdf]             │
# MAGIC └─────────────────────────────────────────────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC ### Recursos Creados
# MAGIC
# MAGIC | Recurso | Nombre | Detalles |
# MAGIC |---------|--------|----------|
# MAGIC | **Tabla source** | `skills_demo.skills_empleados.hr_knowledge_chunks` | 40 chunks de 27 PDFs, Change Data Feed habilitado |
# MAGIC | **VS Endpoint** | `skills_intelligence_vs` | STANDARD, autoscaling |
# MAGIC | **VS Index** | `skills_demo.skills_empleados.hr_knowledge_vs_index` | DELTA_SYNC, TRIGGERED, embeddings gestionados |
# MAGIC | **Embedding Model** | `databricks-gte-large-en` | Modelo de embeddings gestionado por Databricks |
# MAGIC | **Primary Key** | `doc_id` | Formato: `{filename}_{section}_{subsection}` |
# MAGIC
# MAGIC ### Columnas de la Tabla de Chunks
# MAGIC
# MAGIC | Columna | Tipo | Descripción |
# MAGIC |---------|------|-------------|
# MAGIC | `doc_id` | STRING | PK - Identificador único del chunk |
# MAGIC | `folder` | STRING | Carpeta origen (01_framework, 02_validation, etc.) |
# MAGIC | `filename` | STRING | Nombre del PDF |
# MAGIC | `chunk_index` | LONG | Posición del chunk dentro del documento |
# MAGIC | `content` | STRING | Texto del chunk (max ~800 chars) |
# MAGIC | `source` | STRING | Ruta relativa: `folder/filename.pdf` |

# COMMAND ----------

# DBTITLE 1,Step 2 - Create Vector Search Index
# ============================================================
# CREAR VECTOR SEARCH INDEX PARA RAG
# ============================================================
# Pre-requisito: Ejecutar Step 1 para generar los PDFs

import os
from pypdf import PdfReader
from pyspark.sql import Row
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.vectorsearch import (
    DeltaSyncVectorIndexSpecRequest, EmbeddingSourceColumn,
    PipelineType, VectorIndexType, EndpointType
)

w = WorkspaceClient()

# --- 1. Parsear PDFs a chunks ---
base_path = "/Volumes/skills_demo/skills_empleados/hr_documents"
folders = ['01_framework', '02_validation', '03_mobility', '04_recruiting', '05_role_profiles', '06_faq']

docs = []
for folder in folders:
    folder_path = f"{base_path}/{folder}"
    if os.path.exists(folder_path):
        for f in sorted(os.listdir(folder_path)):
            if f.endswith('.pdf'):
                try:
                    reader = PdfReader(f"{folder_path}/{f}")
                    text = "".join(p.extract_text() or "" for p in reader.pages)
                    sections = [s.strip() for s in text.split('\n\n') if len(s.strip()) > 30]
                    if not sections:
                        sections = [text.strip()] if text.strip() else []
                    for i, section in enumerate(sections):
                        if len(section) > 1000:
                            for k, sub in enumerate([section[j:j+800] for j in range(0, len(section), 700)]):
                                docs.append({"doc_id": f"{f.replace('.pdf','')}_{i}_{k}", "folder": folder, "filename": f, "chunk_index": i*10+k, "content": sub.strip(), "source": f"{folder}/{f}"})
                        else:
                            docs.append({"doc_id": f"{f.replace('.pdf','')}_{i}", "folder": folder, "filename": f, "chunk_index": i, "content": section, "source": f"{folder}/{f}"})
                except Exception as e:
                    print(f"  Error: {f}: {e}")

print(f"Parsed {len(docs)} chunks from PDFs")

# --- 2. Guardar en tabla Delta (source para VS) ---
table_name = "skills_demo.skills_empleados.hr_knowledge_chunks"
df = spark.createDataFrame([Row(**d) for d in docs])
df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(table_name)
spark.sql(f"ALTER TABLE {table_name} SET TBLPROPERTIES (delta.enableChangeDataFeed = true)")
print(f"Table {table_name}: {df.count()} rows")

# --- 3. Crear VS Endpoint (si no existe) ---
vs_endpoint = "skills_intelligence_vs"
try:
    w.vector_search_endpoints.get_endpoint(vs_endpoint)
    print(f"Endpoint '{vs_endpoint}' already exists")
except:
    w.vector_search_endpoints.create_endpoint(name=vs_endpoint, endpoint_type=EndpointType.STANDARD)
    print(f"Endpoint '{vs_endpoint}' created")

# --- 4. Crear VS Index ---
index_name = "skills_demo.skills_empleados.hr_knowledge_vs_index"
try:
    w.vector_search_indexes.get_index(index_name)
    print(f"Index '{index_name}' already exists")
except:
    w.vector_search_indexes.create_index(
        name=index_name,
        endpoint_name=vs_endpoint,
        primary_key="doc_id",
        index_type=VectorIndexType.DELTA_SYNC,
        delta_sync_index_spec=DeltaSyncVectorIndexSpecRequest(
            source_table=table_name,
            pipeline_type=PipelineType.TRIGGERED,
            embedding_source_columns=[
                EmbeddingSourceColumn(name="content", embedding_model_endpoint_name="databricks-gte-large-en")
            ]
        )
    )
    print(f"Index '{index_name}' created, syncing...")

# --- 5. Verificar estado ---
import time
for i in range(20):
    idx = w.vector_search_indexes.get_index(index_name)
    if idx.status.ready:
        print(f"\nIndex READY after {(i+1)*10}s")
        break
    time.sleep(10)
    print(f"  Syncing... ({(i+1)*10}s)")
else:
    print("Index still syncing (check later)")

# COMMAND ----------

# DBTITLE 1,Step 3 - Test RAG Query
# ============================================================
# TEST: Buscar documentos relevantes via Vector Search
# ============================================================
from databricks.sdk import WorkspaceClient

w = WorkspaceClient()

# Query de prueba
test_query = "¿Cuál es la política de movilidad interna para cambiar de país?"

results = w.vector_search_indexes.query_index(
    index_name="skills_demo.skills_empleados.hr_knowledge_vs_index",
    columns=["doc_id", "content", "source"],
    query_text=test_query,
    num_results=3
)

print(f"Query: {test_query}")
print(f"{'='*60}")
for i, row in enumerate(results.result.data_array):
    print(f"\n--- Result {i+1} (score: {row[-1]:.3f}) ---")
    print(f"Source: {row[2]}")
    print(f"Content: {row[1][:200]}...")

# COMMAND ----------

# DBTITLE 1,Genie Space - Datos Estructurados
# MAGIC %md
# MAGIC ---
# MAGIC
# MAGIC ## 11. Genie Space: Consultas Estructuradas sobre Datos Gold
# MAGIC
# MAGIC ### Configuración
# MAGIC
# MAGIC | Campo | Valor |
# MAGIC |-------|-------|
# MAGIC | **ID** | `<GENIE_SPACE_ID>` |
# MAGIC | **Nombre** | Skills Intelligence Advisor |
# MAGIC | **URL** | `/genie/rooms/<GENIE_SPACE_ID>` |
# MAGIC
# MAGIC ### Tablas Conectadas
# MAGIC
# MAGIC | Tabla | Descripción | Filas | Uso Principal |
# MAGIC |-------|-------------|-------|---------------|
# MAGIC | `skills_demo.skills_empleados.gold_skill_confidence` | Score de confianza por empleado×skill | 1,752 | Perfil, comparaciones, staleness |
# MAGIC | `skills_demo.skills_empleados.gold_skill_gap` | Análisis de brechas vs rol | 1,757 | Gaps críticos, priorización |
# MAGIC | `skills_demo.skills_empleados.gold_internal_mobility_match` | Matching candidato-vacante | 1,122 | Shortlists, recruiting |
# MAGIC | `skills_demo.skills_empleados.skill_taxonomy_silver` | Catálogo maestro de skills | 68 | Búsqueda, categorías, sinónimos |
# MAGIC | `skills_demo.skills_empleados.gold_skill_normalization` | Mapeo raw → canonical | 5,784 | Trazabilidad de normalización |
# MAGIC
# MAGIC ### Preguntas Ejemplo para Genie
# MAGIC
# MAGIC **Recruiting:**
# MAGIC - "Dame la shortlist para la vacante de ML Engineer"
# MAGIC - "¿Quién tiene score > 75 para Cloud Engineer en Madrid?"
# MAGIC - "¿Cuántos Strong Fit tenemos por departamento?"
# MAGIC
# MAGIC **Gaps:**
# MAGIC - "¿Cuáles son las 5 skills con más gaps críticos?"
# MAGIC - "¿Qué empleados de Data & AI tienen gap en Kubernetes?"
# MAGIC - "Muéstrame el gap analysis para EMP-0042"
# MAGIC
# MAGIC **Confidence:**
# MAGIC - "¿Cuál es la distribución de tiers de confianza?"
# MAGIC - "¿Qué skills tienen más de 50 registros en tier Expert Verified?"
# MAGIC - "¿Cuál es el freshness multiplier promedio por categoría?"
# MAGIC
# MAGIC **Taxonomy:**
# MAGIC - "¿Cuántas skills hay por categoría L1?"
# MAGIC - "¿Qué skills son emergentes?"
# MAGIC - "¿Cuáles son las skills más frecuentes en la organización?"
# MAGIC
# MAGIC ### Complementariedad Genie + Knowledge Assistant
# MAGIC
# MAGIC | Tipo de Pregunta | Quién Responde | Ejemplo |
# MAGIC |-----------------|----------------|----------|
# MAGIC | Datos cuantitativos | **Genie** (SQL) | "¿Cuántos gaps críticos hay en Data & AI?" |
# MAGIC | Políticas y procesos | **Knowledge Assistant** (RAG) | "¿Cuál es el proceso de endorsement?" |
# MAGIC | Combinada | **Multiagente** (ambos) | "Dame la shortlist para ML Engineer y dime qué política de movilidad aplica" |