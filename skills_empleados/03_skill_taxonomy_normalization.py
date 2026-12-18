# Databricks notebook source
# DBTITLE 1,Architecture & Design
# MAGIC %md
# MAGIC # 🎯 Taxonomía Universal de Skills & Normalización
# MAGIC
# MAGIC ## Objetivo
# MAGIC Construir el **catálogo maestro de skills** de la organización y el pipeline de normalización que mapea cualquier mención cruda (en cualquier idioma) a una skill canónica.
# MAGIC
# MAGIC ## Modelo de Datos
# MAGIC
# MAGIC ```
# MAGIC skill_taxonomy_silver (catálogo maestro)
# MAGIC │
# MAGIC ├── skill_canonical_id (PK)
# MAGIC ├── skill_name_en / _es / _de / _fr
# MAGIC ├── category_l1 / l2 / l3 (jerarquía)
# MAGIC ├── esco_uri / onet_code
# MAGIC └── is_technical / is_emerging
# MAGIC         │
# MAGIC         ▼  (1:N)
# MAGIC skill_synonyms_silver (variantes)
# MAGIC │
# MAGIC ├── synonym_text ("K8s", "Maschinelles Lernen", "IA générative")
# MAGIC ├── synonym_language (en/es/de/fr/multi)
# MAGIC ├── synonym_type (abbreviation, translation, brand_name, misspelling)
# MAGIC └── similarity_score
# MAGIC ```
# MAGIC
# MAGIC ## Estrategia de Matching (cascada)
# MAGIC
# MAGIC | Paso | Método | Confianza | Coste |
# MAGIC |------|--------|-----------|-------|
# MAGIC | 1 | Exact match (case-insensitive) | 1.0 | Nulo |
# MAGIC | 2 | Synonym match (tabla) | 0.95 | Nulo |
# MAGIC | 3 | `ai_similarity` (semántico) | 0.7-0.95 | Bajo |
# MAGIC | 4 | `ai_query` (LLM classification) | 0.6-0.9 | Medio |
# MAGIC | 5 | Proponer como nueva skill | -- | Revisión humana |
# MAGIC
# MAGIC ## Idioma Pivote
# MAGIC - **Inglés** como idioma canónico (`skill_name_en`)
# MAGIC - Traducciones disponibles en ES, DE, FR para UI
# MAGIC - Detección de idioma vía `source_language` del CV (ya conocido)

# COMMAND ----------

# DBTITLE 1,Set Context
# MAGIC %sql
# MAGIC USE CATALOG skills_demo;
# MAGIC USE SCHEMA skills_empleados;

# COMMAND ----------

# DBTITLE 1,Taxonomy Header
# MAGIC %md
# MAGIC ## Paso 1: Poblar la Taxonomía Universal
# MAGIC
# MAGIC ~120 skills organizadas en 5 categorías L1, con nombres en 4 idiomas y clasificación ESCO/O*NET.

# COMMAND ----------

# DBTITLE 1,Step 1 - Populate Skill Taxonomy
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- POBLAR SKILL TAXONOMY: Catálogo maestro jerárquico
# MAGIC -- ============================================================
# MAGIC -- Truncamos y repoblamos (idempotente para la demo)
# MAGIC
# MAGIC TRUNCATE TABLE skills_demo.skills_empleados.skill_taxonomy_silver;
# MAGIC
# MAGIC INSERT INTO skills_demo.skills_empleados.skill_taxonomy_silver
# MAGIC (skill_canonical_id, skill_name_en, skill_name_es, skill_name_de, skill_name_fr,
# MAGIC  category_l1, category_l2, category_l3, esco_uri, onet_code,
# MAGIC  is_technical, is_emerging, skill_description, frequency_in_org, created_at, updated_at)
# MAGIC VALUES
# MAGIC -- ===== TECHNOLOGY > Programming Languages =====
# MAGIC ('SKILL-0001', 'Python', 'Python', 'Python', 'Python', 'Technology', 'Programming Languages', 'General Purpose', NULL, '15-1252.00', true, false, 'General-purpose programming language widely used in data science, automation and web development', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0002', 'Java', 'Java', 'Java', 'Java', 'Technology', 'Programming Languages', 'Enterprise', NULL, '15-1252.00', true, false, 'Enterprise programming language for large-scale distributed systems', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0003', 'JavaScript', 'JavaScript', 'JavaScript', 'JavaScript', 'Technology', 'Programming Languages', 'Web', NULL, '15-1252.00', true, false, 'Programming language for web development (frontend and backend)', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0004', 'TypeScript', 'TypeScript', 'TypeScript', 'TypeScript', 'Technology', 'Programming Languages', 'Web', NULL, '15-1252.00', true, false, 'Typed superset of JavaScript for large-scale web applications', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0005', 'SQL', 'SQL', 'SQL', 'SQL', 'Technology', 'Programming Languages', 'Data', NULL, '15-1252.00', true, false, 'Structured Query Language for database management and analytics', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0006', 'Go', 'Go', 'Go', 'Go', 'Technology', 'Programming Languages', 'Systems', NULL, '15-1252.00', true, false, 'Systems programming language designed for cloud infrastructure', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0007', 'Scala', 'Scala', 'Scala', 'Scala', 'Technology', 'Programming Languages', 'Data', NULL, '15-1252.00', true, false, 'Functional programming language running on JVM, used with Apache Spark', 0, current_timestamp(), current_timestamp()),
# MAGIC
# MAGIC -- ===== TECHNOLOGY > Data & AI =====
# MAGIC ('SKILL-0010', 'Machine Learning', 'Aprendizaje Automatico', 'Maschinelles Lernen', 'Apprentissage Automatique', 'Technology', 'Data & AI', 'Machine Learning', 'http://data.europa.eu/esco/skill/S4.4.1', '15-2051.00', true, false, 'Design and implementation of algorithms that learn from data', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0011', 'Deep Learning', 'Aprendizaje Profundo', 'Deep Learning', 'Apprentissage Profond', 'Technology', 'Data & AI', 'Machine Learning', NULL, '15-2051.00', true, false, 'Neural network architectures for complex pattern recognition', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0012', 'Natural Language Processing', 'Procesamiento de Lenguaje Natural', 'Verarbeitung natuerlicher Sprache', 'Traitement du Langage Naturel', 'Technology', 'Data & AI', 'Machine Learning', NULL, '15-2051.00', true, true, 'Processing and understanding human language with AI', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0013', 'Generative AI', 'IA Generativa', 'Generative KI', 'IA Generative', 'Technology', 'Data & AI', 'Artificial Intelligence', NULL, '15-2051.00', true, true, 'AI systems that generate text, images, code and other content (LLMs, diffusion models)', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0014', 'Apache Spark', 'Apache Spark', 'Apache Spark', 'Apache Spark', 'Technology', 'Data & AI', 'Data Engineering', NULL, '15-1252.00', true, false, 'Distributed computing engine for large-scale data processing', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0015', 'Databricks', 'Databricks', 'Databricks', 'Databricks', 'Technology', 'Data & AI', 'Data Engineering', NULL, '15-1252.00', true, false, 'Unified analytics platform for data engineering, science and AI', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0016', 'Delta Lake', 'Delta Lake', 'Delta Lake', 'Delta Lake', 'Technology', 'Data & AI', 'Data Engineering', NULL, '15-1252.00', true, false, 'Open-source storage layer for reliable data lakehouse architecture', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0017', 'MLflow', 'MLflow', 'MLflow', 'MLflow', 'Technology', 'Data & AI', 'MLOps', NULL, '15-2051.00', true, false, 'Open-source platform for ML lifecycle management', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0018', 'Data Governance', 'Gobernanza de Datos', 'Datengovernance', 'Gouvernance des Donnees', 'Technology', 'Data & AI', 'Data Management', 'http://data.europa.eu/esco/skill/S4.1.2', NULL, true, true, 'Policies and processes ensuring data quality, security and compliance', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0019', 'People Analytics', 'People Analytics', 'People Analytics', 'People Analytics', 'Technology', 'Data & AI', 'Analytics', NULL, NULL, true, true, 'Data-driven approach to workforce decisions using HR data', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0020', 'Statistics', 'Estadistica', 'Statistik', 'Statistiques', 'Technology', 'Data & AI', 'Foundations', NULL, '15-2041.00', true, false, 'Mathematical methods for data analysis and inference', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0021', 'Computer Vision', 'Vision por Computador', 'Bildverarbeitung', 'Vision par Ordinateur', 'Technology', 'Data & AI', 'Machine Learning', NULL, '15-2051.00', true, false, 'AI techniques for image and video understanding', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0022', 'TensorFlow', 'TensorFlow', 'TensorFlow', 'TensorFlow', 'Technology', 'Data & AI', 'ML Frameworks', NULL, '15-2051.00', true, false, 'Open-source ML framework by Google', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0023', 'PyTorch', 'PyTorch', 'PyTorch', 'PyTorch', 'Technology', 'Data & AI', 'ML Frameworks', NULL, '15-2051.00', true, false, 'Open-source ML framework by Meta, popular in research', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0024', 'dbt', 'dbt', 'dbt', 'dbt', 'Technology', 'Data & AI', 'Data Engineering', NULL, NULL, true, false, 'Data transformation tool using SQL-based modeling', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0025', 'Kafka', 'Kafka', 'Kafka', 'Kafka', 'Technology', 'Data & AI', 'Data Engineering', NULL, NULL, true, false, 'Distributed event streaming platform for real-time data pipelines', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0026', 'Airflow', 'Airflow', 'Airflow', 'Airflow', 'Technology', 'Data & AI', 'Data Engineering', NULL, NULL, true, false, 'Workflow orchestration platform for data pipelines', 0, current_timestamp(), current_timestamp()),
# MAGIC
# MAGIC -- ===== TECHNOLOGY > Cloud & Infrastructure =====
# MAGIC ('SKILL-0030', 'AWS', 'AWS', 'AWS', 'AWS', 'Technology', 'Cloud & Infrastructure', 'Cloud Platforms', NULL, '15-1244.00', true, false, 'Amazon Web Services cloud computing platform', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0031', 'Azure', 'Azure', 'Azure', 'Azure', 'Technology', 'Cloud & Infrastructure', 'Cloud Platforms', NULL, '15-1244.00', true, false, 'Microsoft Azure cloud computing platform', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0032', 'GCP', 'GCP', 'GCP', 'GCP', 'Technology', 'Cloud & Infrastructure', 'Cloud Platforms', NULL, '15-1244.00', true, false, 'Google Cloud Platform', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0033', 'Kubernetes', 'Kubernetes', 'Kubernetes', 'Kubernetes', 'Technology', 'Cloud & Infrastructure', 'Container Orchestration', NULL, '15-1244.00', true, false, 'Container orchestration platform for deploying and scaling applications', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0034', 'Docker', 'Docker', 'Docker', 'Docker', 'Technology', 'Cloud & Infrastructure', 'Containers', NULL, '15-1244.00', true, false, 'Container platform for packaging and deploying applications', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0035', 'Terraform', 'Terraform', 'Terraform', 'Terraform', 'Technology', 'Cloud & Infrastructure', 'Infrastructure as Code', NULL, '15-1244.00', true, false, 'Infrastructure as Code tool for provisioning cloud resources', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0036', 'CI/CD', 'CI/CD', 'CI/CD', 'CI/CD', 'Technology', 'Cloud & Infrastructure', 'DevOps', NULL, '15-1244.00', true, false, 'Continuous Integration and Continuous Delivery practices', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0037', 'Linux', 'Linux', 'Linux', 'Linux', 'Technology', 'Cloud & Infrastructure', 'Operating Systems', NULL, '15-1244.00', true, false, 'Linux operating system administration', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0038', 'Ansible', 'Ansible', 'Ansible', 'Ansible', 'Technology', 'Cloud & Infrastructure', 'Configuration Management', NULL, '15-1244.00', true, false, 'Automation tool for configuration management and deployment', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0039', 'Helm', 'Helm', 'Helm', 'Helm', 'Technology', 'Cloud & Infrastructure', 'Container Orchestration', NULL, NULL, true, false, 'Package manager for Kubernetes applications', 0, current_timestamp(), current_timestamp()),
# MAGIC
# MAGIC -- ===== TECHNOLOGY > Network & Telecom =====
# MAGIC ('SKILL-0040', 'TCP/IP', 'TCP/IP', 'TCP/IP', 'TCP/IP', 'Technology', 'Network & Telecom', 'Protocols', NULL, '15-1241.00', true, false, 'Core internet protocol suite for network communications', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0041', 'BGP', 'BGP', 'BGP', 'BGP', 'Technology', 'Network & Telecom', 'Routing', NULL, '15-1241.00', true, false, 'Border Gateway Protocol for inter-domain routing', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0042', 'MPLS', 'MPLS', 'MPLS', 'MPLS', 'Technology', 'Network & Telecom', 'Routing', NULL, '15-1241.00', true, false, 'Multiprotocol Label Switching for WAN optimization', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0043', 'SD-WAN', 'SD-WAN', 'SD-WAN', 'SD-WAN', 'Technology', 'Network & Telecom', 'Network Architecture', NULL, '15-1241.00', true, false, 'Software-Defined Wide Area Network technology', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0044', '5G NR', '5G NR', '5G NR', '5G NR', 'Technology', 'Network & Telecom', 'Mobile Networks', NULL, NULL, true, true, '5G New Radio mobile communications standard', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0045', 'Network Security', 'Seguridad de Red', 'Netzwerksicherheit', 'Securite Reseau', 'Technology', 'Network & Telecom', 'Security', NULL, '15-1212.00', true, false, 'Protection of network infrastructure and traffic', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0046', 'Network Automation', 'Automatizacion de Red', 'Netzwerkautomatisierung', 'Automatisation Reseau', 'Technology', 'Network & Telecom', 'Automation', NULL, NULL, true, true, 'Programmatic configuration and management of network devices', 0, current_timestamp(), current_timestamp()),
# MAGIC
# MAGIC -- ===== TECHNOLOGY > Cybersecurity =====
# MAGIC ('SKILL-0050', 'SIEM', 'SIEM', 'SIEM', 'SIEM', 'Technology', 'Cybersecurity', 'Security Operations', NULL, '15-1212.00', true, false, 'Security Information and Event Management systems', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0051', 'Threat Intelligence', 'Inteligencia de Amenazas', 'Bedrohungsanalyse', 'Renseignement sur les Menaces', 'Technology', 'Cybersecurity', 'Threat Management', NULL, '15-1212.00', true, false, 'Collection and analysis of cyber threat information', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0052', 'Incident Response', 'Respuesta a Incidentes', 'Incident Response', 'Reponse aux Incidents', 'Technology', 'Cybersecurity', 'Security Operations', NULL, '15-1212.00', true, false, 'Procedures for detecting, containing and recovering from security incidents', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0053', 'Penetration Testing', 'Pruebas de Penetracion', 'Penetrationstests', 'Tests de Penetration', 'Technology', 'Cybersecurity', 'Offensive Security', NULL, '15-1212.00', true, false, 'Authorized simulated attacks to evaluate system security', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0054', 'Zero Trust', 'Confianza Cero', 'Zero Trust', 'Zero Trust', 'Technology', 'Cybersecurity', 'Architecture', NULL, NULL, true, true, 'Security model that requires verification for every access request', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0055', 'IAM', 'IAM', 'IAM', 'IAM', 'Technology', 'Cybersecurity', 'Identity', NULL, '15-1212.00', true, false, 'Identity and Access Management systems and practices', 0, current_timestamp(), current_timestamp()),
# MAGIC
# MAGIC -- ===== TECHNOLOGY > Software Engineering =====
# MAGIC ('SKILL-0060', 'Microservices', 'Microservicios', 'Microservices', 'Microservices', 'Technology', 'Software Engineering', 'Architecture', NULL, '15-1252.00', true, false, 'Architectural pattern of loosely coupled, independently deployable services', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0061', 'REST APIs', 'APIs REST', 'REST APIs', 'APIs REST', 'Technology', 'Software Engineering', 'APIs', NULL, '15-1252.00', true, false, 'RESTful API design and implementation', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0062', 'React', 'React', 'React', 'React', 'Technology', 'Software Engineering', 'Frontend', NULL, '15-1252.00', true, false, 'JavaScript library for building user interfaces', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0063', 'Node.js', 'Node.js', 'Node.js', 'Node.js', 'Technology', 'Software Engineering', 'Backend', NULL, '15-1252.00', true, false, 'JavaScript runtime for server-side applications', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0064', 'Git', 'Git', 'Git', 'Git', 'Technology', 'Software Engineering', 'Version Control', NULL, '15-1252.00', true, false, 'Distributed version control system', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0065', 'Agile', 'Agile', 'Agile', 'Agile', 'Technology', 'Software Engineering', 'Methodology', NULL, NULL, false, false, 'Iterative software development methodology', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0066', 'TDD', 'TDD', 'TDD', 'TDD', 'Technology', 'Software Engineering', 'Quality', NULL, NULL, true, false, 'Test-Driven Development methodology', 0, current_timestamp(), current_timestamp()),
# MAGIC
# MAGIC -- ===== BUSINESS > Product & Strategy =====
# MAGIC ('SKILL-0070', 'Product Strategy', 'Estrategia de Producto', 'Produktstrategie', 'Strategie Produit', 'Business', 'Product & Strategy', 'Strategy', NULL, '11-2021.00', false, false, 'Defining product vision, roadmap and market positioning', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0071', 'Stakeholder Management', 'Gestion de Stakeholders', 'Stakeholder-Management', 'Gestion des Parties Prenantes', 'Business', 'Product & Strategy', 'Communication', NULL, '11-2021.00', false, false, 'Managing relationships with internal and external stakeholders', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0072', 'OKRs', 'OKRs', 'OKRs', 'OKRs', 'Business', 'Product & Strategy', 'Goal Setting', NULL, NULL, false, false, 'Objectives and Key Results goal-setting framework', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0073', 'A/B Testing', 'Tests A/B', 'A/B-Tests', 'Tests A/B', 'Business', 'Product & Strategy', 'Experimentation', NULL, NULL, false, false, 'Controlled experiments to compare product variations', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0074', 'Business Case Development', 'Desarrollo de Caso de Negocio', 'Business Case Entwicklung', 'Developpement de Business Case', 'Business', 'Product & Strategy', 'Finance', NULL, NULL, false, false, 'Building financial justification for strategic initiatives', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0075', 'Market Analysis', 'Analisis de Mercado', 'Marktanalyse', 'Analyse de Marche', 'Business', 'Product & Strategy', 'Research', NULL, NULL, false, false, 'Research and analysis of market trends and competitors', 0, current_timestamp(), current_timestamp()),
# MAGIC
# MAGIC -- ===== BUSINESS > Project Management =====
# MAGIC ('SKILL-0080', 'Project Management', 'Gestion de Proyectos', 'Projektmanagement', 'Gestion de Projet', 'Business', 'Project Management', 'General', 'http://data.europa.eu/esco/skill/S5.1', '13-1082.00', false, false, 'Planning, executing and closing projects within scope, time and budget', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0081', 'Scrum', 'Scrum', 'Scrum', 'Scrum', 'Business', 'Project Management', 'Agile Frameworks', NULL, NULL, false, false, 'Agile framework for iterative product development', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0082', 'Change Management', 'Gestion del Cambio', 'Veraenderungsmanagement', 'Conduite du Changement', 'Business', 'Project Management', 'Organizational', NULL, NULL, false, false, 'Managing organizational transitions and transformations', 0, current_timestamp(), current_timestamp()),
# MAGIC
# MAGIC -- ===== LEADERSHIP =====
# MAGIC ('SKILL-0090', 'Leadership', 'Liderazgo', 'Fuehrung', 'Leadership', 'Leadership', 'People Leadership', 'General', 'http://data.europa.eu/esco/skill/S6.1', NULL, false, false, 'Ability to guide, inspire and influence teams', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0091', 'Communication', 'Comunicacion', 'Kommunikation', 'Communication', 'Leadership', 'People Leadership', 'Communication', 'http://data.europa.eu/esco/skill/S6.2', NULL, false, false, 'Clear and effective verbal and written communication', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0092', 'Mentoring', 'Mentoria', 'Mentoring', 'Mentorat', 'Leadership', 'People Leadership', 'Development', NULL, NULL, false, false, 'Guiding and supporting professional development of others', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0093', 'Strategic Thinking', 'Pensamiento Estrategico', 'Strategisches Denken', 'Pensee Strategique', 'Leadership', 'Executive', 'Strategy', NULL, NULL, false, false, 'Ability to define long-term vision and align resources', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0094', 'Problem Solving', 'Resolucion de Problemas', 'Problemloesung', 'Resolution de Problemes', 'Leadership', 'Critical Thinking', 'Analysis', NULL, NULL, false, false, 'Systematic approach to identifying and resolving complex issues', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0095', 'Teamwork', 'Trabajo en Equipo', 'Teamarbeit', 'Travail en Equipe', 'Leadership', 'Collaboration', 'General', NULL, NULL, false, false, 'Effective collaboration within diverse teams', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0096', 'Negotiation', 'Negociacion', 'Verhandlung', 'Negociation', 'Leadership', 'Communication', 'Influence', NULL, NULL, false, false, 'Reaching agreements through discussion and compromise', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0097', 'Decision Making', 'Toma de Decisiones', 'Entscheidungsfindung', 'Prise de Decision', 'Leadership', 'Critical Thinking', 'Judgment', NULL, NULL, false, false, 'Making timely, well-reasoned decisions under uncertainty', 0, current_timestamp(), current_timestamp()),
# MAGIC
# MAGIC -- ===== DOMAIN > People & HR =====
# MAGIC ('SKILL-0100', 'Talent Management', 'Gestion del Talento', 'Talentmanagement', 'Gestion des Talents', 'Domain', 'People & HR', 'Talent', NULL, '13-1071.00', false, false, 'Strategies for attracting, developing and retaining talent', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0101', 'Performance Management', 'Gestion del Desempeno', 'Leistungsmanagement', 'Gestion de la Performance', 'Domain', 'People & HR', 'Development', NULL, '13-1071.00', false, false, 'Systems for evaluating and improving employee performance', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0102', 'Succession Planning', 'Planificacion de Sucesion', 'Nachfolgeplanung', 'Planification de Succession', 'Domain', 'People & HR', 'Strategy', NULL, '13-1071.00', false, false, 'Identifying and developing future organizational leaders', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0103', 'Compensation & Benefits', 'Compensacion y Beneficios', 'Verguetung und Benefits', 'Remuneration et Avantages', 'Domain', 'People & HR', 'Compensation', NULL, '13-1071.00', false, false, 'Design and administration of pay and benefits programs', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0104', 'Learning & Development', 'Formacion y Desarrollo', 'Lernen und Entwicklung', 'Formation et Developpement', 'Domain', 'People & HR', 'Learning', NULL, '13-1071.00', false, false, 'Programs for continuous employee skill development', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0105', 'Workforce Planning', 'Planificacion de Plantilla', 'Personalplanung', 'Planification des Effectifs', 'Domain', 'People & HR', 'Strategy', NULL, '13-1071.00', false, false, 'Forecasting and planning workforce needs', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0106', 'HR Analytics', 'Analitica de RRHH', 'HR-Analytik', 'Analytique RH', 'Domain', 'People & HR', 'Analytics', NULL, NULL, false, true, 'Using data to inform HR decisions and measure impact', 0, current_timestamp(), current_timestamp()),
# MAGIC ('SKILL-0107', 'Employer Branding', 'Marca Empleadora', 'Arbeitgebermarke', 'Marque Employeur', 'Domain', 'People & HR', 'Attraction', NULL, NULL, false, false, 'Building and promoting company reputation as employer', 0, current_timestamp(), current_timestamp());
# MAGIC
# MAGIC SELECT category_l1, category_l2, COUNT(*) AS num_skills
# MAGIC FROM skills_demo.skills_empleados.skill_taxonomy_silver
# MAGIC GROUP BY category_l1, category_l2
# MAGIC ORDER BY category_l1, category_l2;

# COMMAND ----------

# DBTITLE 1,Synonyms Header
# MAGIC %md
# MAGIC ## Paso 2: Poblar Sinónimos y Equivalencias
# MAGIC
# MAGIC Variantes por skill: abreviaciones, traducciones parciales, brand names, typos comunes.

# COMMAND ----------

# DBTITLE 1,Step 2 - Populate Synonyms
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- POBLAR SKILL SYNONYMS: Variantes multiidioma
# MAGIC -- ============================================================
# MAGIC
# MAGIC TRUNCATE TABLE skills_demo.skills_empleados.skill_synonyms_silver;
# MAGIC
# MAGIC INSERT INTO skills_demo.skills_empleados.skill_synonyms_silver
# MAGIC (synonym_id, skill_canonical_id, synonym_text, synonym_language, synonym_type, similarity_score, source, is_approved, created_at)
# MAGIC SELECT uuid(), skill_canonical_id, synonym_text, synonym_language, synonym_type, similarity_score, source, is_approved, current_timestamp()
# MAGIC FROM VALUES
# MAGIC -- === Python ===
# MAGIC ('SKILL-0001', 'Python 3', 'en', 'alternate_name', 0.98, 'manual', true),
# MAGIC ('SKILL-0001', 'Python programming', 'en', 'alternate_name', 0.95, 'manual', true),
# MAGIC ('SKILL-0001', 'Programmation Python', 'fr', 'translation', 0.95, 'manual', true),
# MAGIC ('SKILL-0001', 'Python-Programmierung', 'de', 'translation', 0.95, 'manual', true),
# MAGIC ('SKILL-0001', 'Programacion en Python', 'es', 'translation', 0.95, 'manual', true),
# MAGIC
# MAGIC -- === JavaScript / TypeScript ===
# MAGIC ('SKILL-0003', 'JS', 'multi', 'abbreviation', 0.95, 'manual', true),
# MAGIC ('SKILL-0003', 'ECMAScript', 'en', 'alternate_name', 0.90, 'manual', true),
# MAGIC ('SKILL-0003', 'Vanilla JS', 'en', 'alternate_name', 0.85, 'manual', true),
# MAGIC ('SKILL-0004', 'TS', 'multi', 'abbreviation', 0.95, 'manual', true),
# MAGIC
# MAGIC -- === Machine Learning ===
# MAGIC ('SKILL-0010', 'ML', 'multi', 'abbreviation', 0.95, 'manual', true),
# MAGIC ('SKILL-0010', 'Machine Learning Engineering', 'en', 'alternate_name', 0.92, 'manual', true),
# MAGIC ('SKILL-0010', 'Aprendizaje de Maquina', 'es', 'translation', 0.90, 'ai_detected', true),
# MAGIC ('SKILL-0010', 'Apprentissage Machine', 'fr', 'alternate_name', 0.90, 'ai_detected', true),
# MAGIC ('SKILL-0010', 'Maschinelles Lernen und KI', 'de', 'alternate_name', 0.85, 'ai_detected', true),
# MAGIC
# MAGIC -- === Deep Learning ===
# MAGIC ('SKILL-0011', 'DL', 'multi', 'abbreviation', 0.90, 'manual', true),
# MAGIC ('SKILL-0011', 'Neural Networks', 'en', 'alternate_name', 0.85, 'manual', true),
# MAGIC ('SKILL-0011', 'Redes Neuronales', 'es', 'translation', 0.85, 'manual', true),
# MAGIC ('SKILL-0011', 'Neuronale Netze', 'de', 'translation', 0.85, 'manual', true),
# MAGIC ('SKILL-0011', 'Reseaux Neuronaux', 'fr', 'translation', 0.85, 'manual', true),
# MAGIC
# MAGIC -- === Generative AI ===
# MAGIC ('SKILL-0013', 'GenAI', 'multi', 'abbreviation', 0.95, 'manual', true),
# MAGIC ('SKILL-0013', 'Gen AI', 'multi', 'abbreviation', 0.95, 'manual', true),
# MAGIC ('SKILL-0013', 'LLMs', 'en', 'alternate_name', 0.85, 'manual', true),
# MAGIC ('SKILL-0013', 'Large Language Models', 'en', 'alternate_name', 0.85, 'manual', true),
# MAGIC ('SKILL-0013', 'Inteligencia Artificial Generativa', 'es', 'translation', 0.95, 'manual', true),
# MAGIC ('SKILL-0013', 'Generative Kuenstliche Intelligenz', 'de', 'translation', 0.90, 'manual', true),
# MAGIC ('SKILL-0013', 'Intelligence Artificielle Generative', 'fr', 'translation', 0.95, 'manual', true),
# MAGIC
# MAGIC -- === Kubernetes ===
# MAGIC ('SKILL-0033', 'K8s', 'multi', 'abbreviation', 0.98, 'manual', true),
# MAGIC ('SKILL-0033', 'Kube', 'multi', 'abbreviation', 0.90, 'manual', true),
# MAGIC ('SKILL-0033', 'Container Orchestration', 'en', 'alternate_name', 0.80, 'manual', true),
# MAGIC ('SKILL-0033', 'Orquestacion de Contenedores', 'es', 'translation', 0.80, 'manual', true),
# MAGIC ('SKILL-0033', 'Kuberneets', 'en', 'misspelling', 0.95, 'ai_detected', true),
# MAGIC
# MAGIC -- === Data Governance ===
# MAGIC ('SKILL-0018', 'Data Quality', 'en', 'alternate_name', 0.75, 'manual', true),
# MAGIC ('SKILL-0018', 'Calidad de Datos', 'es', 'translation', 0.80, 'manual', true),
# MAGIC ('SKILL-0018', 'Datenqualitaet', 'de', 'translation', 0.80, 'manual', true),
# MAGIC ('SKILL-0018', 'Gouvernance de Donnees', 'fr', 'translation', 0.95, 'manual', true),
# MAGIC ('SKILL-0018', 'Data Stewardship', 'en', 'alternate_name', 0.80, 'manual', true),
# MAGIC
# MAGIC -- === People Analytics ===
# MAGIC ('SKILL-0019', 'HR Analytics', 'en', 'alternate_name', 0.90, 'manual', true),
# MAGIC ('SKILL-0019', 'Workforce Analytics', 'en', 'alternate_name', 0.88, 'manual', true),
# MAGIC ('SKILL-0019', 'Analitica de Personas', 'es', 'translation', 0.90, 'manual', true),
# MAGIC ('SKILL-0019', 'Personalanalytik', 'de', 'translation', 0.90, 'manual', true),
# MAGIC ('SKILL-0019', 'Analytique des Personnes', 'fr', 'translation', 0.90, 'manual', true),
# MAGIC
# MAGIC -- === CI/CD ===
# MAGIC ('SKILL-0036', 'Continuous Integration', 'en', 'alternate_name', 0.85, 'manual', true),
# MAGIC ('SKILL-0036', 'Continuous Delivery', 'en', 'alternate_name', 0.85, 'manual', true),
# MAGIC ('SKILL-0036', 'Continuous Deployment', 'en', 'alternate_name', 0.85, 'manual', true),
# MAGIC ('SKILL-0036', 'DevOps Pipelines', 'en', 'alternate_name', 0.75, 'manual', true),
# MAGIC ('SKILL-0036', 'Integracion Continua', 'es', 'translation', 0.90, 'manual', true),
# MAGIC
# MAGIC -- === Project Management ===
# MAGIC ('SKILL-0080', 'PM', 'multi', 'abbreviation', 0.80, 'manual', true),
# MAGIC ('SKILL-0080', 'Projektmanagement', 'de', 'translation', 0.98, 'manual', true),
# MAGIC ('SKILL-0080', 'Gestion de projets', 'fr', 'translation', 0.95, 'manual', true),
# MAGIC ('SKILL-0080', 'Gestion de Proyectos', 'es', 'translation', 0.98, 'manual', true),
# MAGIC
# MAGIC -- === Leadership ===
# MAGIC ('SKILL-0090', 'People Management', 'en', 'alternate_name', 0.85, 'manual', true),
# MAGIC ('SKILL-0090', 'Team Leadership', 'en', 'alternate_name', 0.90, 'manual', true),
# MAGIC ('SKILL-0090', 'Liderazgo de Equipos', 'es', 'translation', 0.90, 'manual', true),
# MAGIC ('SKILL-0090', 'Teamfuehrung', 'de', 'translation', 0.90, 'manual', true),
# MAGIC ('SKILL-0090', 'Management d equipe', 'fr', 'translation', 0.90, 'manual', true),
# MAGIC
# MAGIC -- === AWS / Azure / GCP ===
# MAGIC ('SKILL-0030', 'Amazon Web Services', 'en', 'alternate_name', 0.98, 'manual', true),
# MAGIC ('SKILL-0031', 'Microsoft Azure', 'en', 'alternate_name', 0.98, 'manual', true),
# MAGIC ('SKILL-0031', 'Azure Cloud', 'en', 'alternate_name', 0.95, 'manual', true),
# MAGIC ('SKILL-0032', 'Google Cloud', 'en', 'alternate_name', 0.95, 'manual', true),
# MAGIC ('SKILL-0032', 'Google Cloud Platform', 'en', 'alternate_name', 0.98, 'manual', true),
# MAGIC
# MAGIC -- === NLP ===
# MAGIC ('SKILL-0012', 'NLP', 'multi', 'abbreviation', 0.95, 'manual', true),
# MAGIC ('SKILL-0012', 'PLN', 'es', 'abbreviation', 0.90, 'manual', true),
# MAGIC ('SKILL-0012', 'Text Mining', 'en', 'alternate_name', 0.75, 'manual', true),
# MAGIC ('SKILL-0012', 'Procesamiento del Lenguaje Natural', 'es', 'translation', 0.95, 'manual', true)
# MAGIC
# MAGIC AS t(skill_canonical_id, synonym_text, synonym_language, synonym_type, similarity_score, source, is_approved);
# MAGIC
# MAGIC SELECT synonym_type, synonym_language, COUNT(*) AS cnt
# MAGIC FROM skills_demo.skills_empleados.skill_synonyms_silver
# MAGIC GROUP BY synonym_type, synonym_language
# MAGIC ORDER BY synonym_type, cnt DESC;

# COMMAND ----------

# DBTITLE 1,Normalization Header
# MAGIC %md
# MAGIC ## Paso 3: Pipeline de Normalización (Cascada)
# MAGIC
# MAGIC Aplica matching en cascada contra `cv_skills_exploded`:
# MAGIC 1. **Exact match** contra `skill_name_en/es/de/fr` (case-insensitive)
# MAGIC 2. **Synonym match** contra `skill_synonyms_silver` (case-insensitive)
# MAGIC 3. **Semantic similarity** via `ai_similarity` para candidatos cercanos
# MAGIC 4. **LLM fallback** para skills ambiguas
# MAGIC 5. **Propuesta nueva** para skills no existentes

# COMMAND ----------

# DBTITLE 1,Step 3A - Exact Match
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- PASO 3A: EXACT MATCH - Nombre canónico directo
# MAGIC -- ============================================================
# MAGIC -- Matching case-insensitive contra skill_name en los 4 idiomas.
# MAGIC
# MAGIC CREATE OR REPLACE TEMPORARY VIEW v_exact_matches AS
# MAGIC
# MAGIC SELECT
# MAGIC   s.skill_extraction_id,
# MAGIC   s.cv_id,
# MAGIC   s.skill_original_text,
# MAGIC   s.source_language,
# MAGIC   t.skill_canonical_id,
# MAGIC   t.skill_name_en,
# MAGIC   'exact_match' AS normalization_method,
# MAGIC   1.0 AS normalization_score
# MAGIC FROM skills_demo.skills_empleados.cv_skills_exploded s
# MAGIC INNER JOIN skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC   ON LOWER(TRIM(s.skill_original_text)) = LOWER(t.skill_name_en)
# MAGIC   OR LOWER(TRIM(s.skill_original_text)) = LOWER(t.skill_name_es)
# MAGIC   OR LOWER(TRIM(s.skill_original_text)) = LOWER(t.skill_name_de)
# MAGIC   OR LOWER(TRIM(s.skill_original_text)) = LOWER(t.skill_name_fr)
# MAGIC WHERE s.is_normalized = FALSE;
# MAGIC
# MAGIC SELECT 'Exact matches found' AS step, COUNT(*) AS cnt FROM v_exact_matches;

# COMMAND ----------

# DBTITLE 1,Step 3B - Synonym Match
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- PASO 3B: SYNONYM MATCH - Via tabla de sinónimos
# MAGIC -- ============================================================
# MAGIC -- Para skills que no hicieron exact match, buscar en sinónimos.
# MAGIC
# MAGIC CREATE OR REPLACE TEMPORARY VIEW v_synonym_matches AS
# MAGIC
# MAGIC SELECT
# MAGIC   s.skill_extraction_id,
# MAGIC   s.cv_id,
# MAGIC   s.skill_original_text,
# MAGIC   s.source_language,
# MAGIC   syn.skill_canonical_id,
# MAGIC   t.skill_name_en,
# MAGIC   'synonym_match' AS normalization_method,
# MAGIC   syn.similarity_score AS normalization_score
# MAGIC FROM skills_demo.skills_empleados.cv_skills_exploded s
# MAGIC INNER JOIN skills_demo.skills_empleados.skill_synonyms_silver syn
# MAGIC   ON LOWER(TRIM(s.skill_original_text)) = LOWER(TRIM(syn.synonym_text))
# MAGIC INNER JOIN skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC   ON syn.skill_canonical_id = t.skill_canonical_id
# MAGIC WHERE s.is_normalized = FALSE
# MAGIC   AND s.skill_extraction_id NOT IN (SELECT skill_extraction_id FROM v_exact_matches)
# MAGIC   AND syn.is_approved = TRUE;
# MAGIC
# MAGIC SELECT 'Synonym matches found' AS step, COUNT(*) AS cnt FROM v_synonym_matches;

# COMMAND ----------

# DBTITLE 1,Step 3C - Semantic Similarity
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- PASO 3C: SEMANTIC SIMILARITY - ai_similarity para fuzzy matches
# MAGIC -- ============================================================
# MAGIC -- Para las skills restantes, calcular similitud semántica
# MAGIC -- contra los nombres canónicos. Threshold: >= 0.75
# MAGIC
# MAGIC CREATE OR REPLACE TEMPORARY VIEW v_unmatched AS
# MAGIC SELECT DISTINCT skill_extraction_id, skill_original_text, source_language, cv_id
# MAGIC FROM skills_demo.skills_empleados.cv_skills_exploded
# MAGIC WHERE is_normalized = FALSE
# MAGIC   AND skill_extraction_id NOT IN (SELECT skill_extraction_id FROM v_exact_matches)
# MAGIC   AND skill_extraction_id NOT IN (SELECT skill_extraction_id FROM v_synonym_matches);
# MAGIC
# MAGIC -- Aplicar ai_similarity contra el top 200 skills de la taxonomía
# MAGIC -- (en producción se usaría Vector Search; aquí usamos ai_similarity para la demo)
# MAGIC CREATE OR REPLACE TEMPORARY VIEW v_semantic_matches AS
# MAGIC
# MAGIC WITH candidates AS (
# MAGIC   SELECT
# MAGIC     u.skill_extraction_id,
# MAGIC     u.cv_id,
# MAGIC     u.skill_original_text,
# MAGIC     u.source_language,
# MAGIC     t.skill_canonical_id,
# MAGIC     t.skill_name_en,
# MAGIC     ai_similarity(u.skill_original_text, t.skill_name_en) AS sim_score
# MAGIC   FROM v_unmatched u
# MAGIC   CROSS JOIN skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC ),
# MAGIC ranked AS (
# MAGIC   SELECT *,
# MAGIC     ROW_NUMBER() OVER (PARTITION BY skill_extraction_id ORDER BY sim_score DESC) AS rn
# MAGIC   FROM candidates
# MAGIC   WHERE sim_score >= 0.75
# MAGIC )
# MAGIC SELECT
# MAGIC   skill_extraction_id,
# MAGIC   cv_id,
# MAGIC   skill_original_text,
# MAGIC   source_language,
# MAGIC   skill_canonical_id,
# MAGIC   skill_name_en,
# MAGIC   'embedding_similarity' AS normalization_method,
# MAGIC   sim_score AS normalization_score
# MAGIC FROM ranked
# MAGIC WHERE rn = 1;
# MAGIC
# MAGIC SELECT 'Semantic matches found' AS step, COUNT(*) AS cnt FROM v_semantic_matches;

# COMMAND ----------

# DBTITLE 1,Step 3D - Consolidate Matches
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- PASO 3D: CONSOLIDAR TODOS LOS MATCHES
# MAGIC -- ============================================================
# MAGIC -- Union de los 3 métodos y actualizar cv_skills_exploded.
# MAGIC
# MAGIC CREATE OR REPLACE TEMPORARY VIEW v_all_matches AS
# MAGIC SELECT * FROM v_exact_matches
# MAGIC UNION ALL
# MAGIC SELECT * FROM v_synonym_matches
# MAGIC UNION ALL
# MAGIC SELECT * FROM v_semantic_matches;
# MAGIC
# MAGIC -- Resumen de normalización
# MAGIC SELECT 
# MAGIC   normalization_method,
# MAGIC   COUNT(*) AS num_matches,
# MAGIC   ROUND(AVG(normalization_score), 3) AS avg_score,
# MAGIC   ROUND(MIN(normalization_score), 3) AS min_score
# MAGIC FROM v_all_matches
# MAGIC GROUP BY normalization_method
# MAGIC ORDER BY num_matches DESC;

# COMMAND ----------

# DBTITLE 1,Step 3E - Write gold_skill_normalization
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- PASO 3E: ESCRIBIR GOLD_SKILL_NORMALIZATION
# MAGIC -- ============================================================
# MAGIC -- Log completo de trazabilidad de normalización.
# MAGIC
# MAGIC CREATE OR REPLACE TABLE skills_demo.skills_empleados.gold_skill_normalization AS
# MAGIC
# MAGIC SELECT
# MAGIC   uuid() AS normalization_id,
# MAGIC   m.skill_original_text AS original_text,
# MAGIC   m.source_language AS original_language,
# MAGIC   -- Traduccion: si el idioma no es EN, el texto traducido es el skill_name_en
# MAGIC   CASE 
# MAGIC     WHEN m.source_language != 'en' THEN m.skill_name_en
# MAGIC     ELSE NULL
# MAGIC   END AS translated_text,
# MAGIC   m.skill_canonical_id,
# MAGIC   m.skill_name_en,
# MAGIC   m.normalization_method,
# MAGIC   m.normalization_score AS similarity_score,
# MAGIC   -- Synonym ID (si aplica)
# MAGIC   syn.synonym_id AS matched_synonym_id,
# MAGIC   FALSE AS is_new_skill,
# MAGIC   CASE WHEN m.normalization_score < 0.8 THEN TRUE ELSE FALSE END AS requires_review,
# MAGIC   e.cv_id AS source_cv_id,
# MAGIC   r.employee_id AS source_employee_id,
# MAGIC   current_timestamp() AS normalized_at
# MAGIC FROM v_all_matches m
# MAGIC LEFT JOIN skills_demo.skills_empleados.cv_skills_exploded e
# MAGIC   ON m.skill_extraction_id = e.skill_extraction_id
# MAGIC LEFT JOIN skills_demo.skills_empleados.cv_registry r
# MAGIC   ON e.cv_id = r.cv_id
# MAGIC LEFT JOIN skills_demo.skills_empleados.skill_synonyms_silver syn
# MAGIC   ON LOWER(TRIM(m.skill_original_text)) = LOWER(TRIM(syn.synonym_text))
# MAGIC   AND syn.skill_canonical_id = m.skill_canonical_id;
# MAGIC
# MAGIC -- Skills que NO pudieron normalizarse (propuestas nuevas)
# MAGIC INSERT INTO skills_demo.skills_empleados.gold_skill_normalization
# MAGIC (normalization_id, original_text, original_language, translated_text,
# MAGIC  skill_canonical_id, skill_name_en, normalization_method, similarity_score,
# MAGIC  matched_synonym_id, is_new_skill, requires_review, source_cv_id, source_employee_id, normalized_at)
# MAGIC SELECT
# MAGIC   uuid(),
# MAGIC   u.skill_original_text,
# MAGIC   u.source_language,
# MAGIC   NULL,
# MAGIC   NULL,
# MAGIC   NULL,
# MAGIC   'unmatched',
# MAGIC   NULL,
# MAGIC   NULL,
# MAGIC   TRUE,
# MAGIC   TRUE,
# MAGIC   u.cv_id,
# MAGIC   NULL,
# MAGIC   current_timestamp()
# MAGIC FROM v_unmatched u
# MAGIC WHERE u.skill_extraction_id NOT IN (SELECT skill_extraction_id FROM v_semantic_matches);
# MAGIC
# MAGIC -- Resumen final
# MAGIC SELECT 
# MAGIC   normalization_method,
# MAGIC   is_new_skill,
# MAGIC   requires_review,
# MAGIC   COUNT(*) AS cnt
# MAGIC FROM skills_demo.skills_empleados.gold_skill_normalization
# MAGIC GROUP BY normalization_method, is_new_skill, requires_review
# MAGIC ORDER BY cnt DESC;

# COMMAND ----------

# DBTITLE 1,Examples Header
# MAGIC %md
# MAGIC ## Paso 4: Ejemplos Concretos de Normalización
# MAGIC
# MAGIC Demostración de cómo se resuelven skills específicas en la cascada.

# COMMAND ----------

# DBTITLE 1,Step 4 - Normalization Examples
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- EJEMPLOS: Cómo se normaliza cada tipo de input
# MAGIC -- ============================================================
# MAGIC
# MAGIC -- Simular la cascada para 10 inputs concretos
# MAGIC WITH test_inputs AS (
# MAGIC   SELECT * FROM (VALUES
# MAGIC     ('Python', 'en'),
# MAGIC     ('Maschinelles Lernen', 'de'),
# MAGIC     ('K8s', 'en'),
# MAGIC     ('Gestion de Proyectos', 'es'),
# MAGIC     ('GenAI', 'en'),
# MAGIC     ('Apprentissage Automatique', 'fr'),
# MAGIC     ('People Analytics', 'en'),
# MAGIC     ('Data Governance', 'en'),
# MAGIC     ('Kuberneets', 'en'),
# MAGIC     ('Inteligencia Artificial Generativa', 'es')
# MAGIC   ) AS t(skill_text, lang)
# MAGIC ),
# MAGIC
# MAGIC -- Paso 1: Exact match
# MAGIC exact AS (
# MAGIC   SELECT i.skill_text, i.lang, t.skill_canonical_id, t.skill_name_en,
# MAGIC          'exact_match' AS method, 1.0 AS score
# MAGIC   FROM test_inputs i
# MAGIC   JOIN skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC     ON LOWER(i.skill_text) = LOWER(t.skill_name_en)
# MAGIC     OR LOWER(i.skill_text) = LOWER(t.skill_name_es)
# MAGIC     OR LOWER(i.skill_text) = LOWER(t.skill_name_de)
# MAGIC     OR LOWER(i.skill_text) = LOWER(t.skill_name_fr)
# MAGIC ),
# MAGIC
# MAGIC -- Paso 2: Synonym match (para los que no hicieron exact)
# MAGIC synonym AS (
# MAGIC   SELECT i.skill_text, i.lang, syn.skill_canonical_id, t.skill_name_en,
# MAGIC          'synonym_match' AS method, syn.similarity_score AS score
# MAGIC   FROM test_inputs i
# MAGIC   JOIN skills_demo.skills_empleados.skill_synonyms_silver syn
# MAGIC     ON LOWER(i.skill_text) = LOWER(syn.synonym_text)
# MAGIC   JOIN skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC     ON syn.skill_canonical_id = t.skill_canonical_id
# MAGIC   WHERE i.skill_text NOT IN (SELECT skill_text FROM exact)
# MAGIC )
# MAGIC
# MAGIC SELECT skill_text AS input_original, lang AS idioma, skill_name_en AS skill_canonica, method AS metodo, ROUND(score, 2) AS confianza FROM exact
# MAGIC UNION ALL
# MAGIC SELECT skill_text, lang, skill_name_en, method, ROUND(score, 2) FROM synonym
# MAGIC ORDER BY input_original;

# COMMAND ----------

# DBTITLE 1,Step 4 - Skill Adjacency Detection
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- SKILLS ADYACENTES: Relaciones entre skills por co-ocurrencia
# MAGIC -- ============================================================
# MAGIC -- Detectar skills que aparecen juntas frecuentemente en los mismos CVs.
# MAGIC -- Esto alimenta la lógica de "skills adyacentes" para recomendaciones.
# MAGIC
# MAGIC CREATE OR REPLACE VIEW skills_demo.skills_empleados.v_skill_adjacency AS
# MAGIC
# MAGIC WITH normalized_skills AS (
# MAGIC   SELECT DISTINCT source_cv_id, skill_canonical_id, skill_name_en
# MAGIC   FROM skills_demo.skills_empleados.gold_skill_normalization
# MAGIC   WHERE skill_canonical_id IS NOT NULL
# MAGIC ),
# MAGIC skill_counts AS (
# MAGIC   SELECT skill_canonical_id, COUNT(DISTINCT source_cv_id) AS cv_count
# MAGIC   FROM normalized_skills
# MAGIC   GROUP BY skill_canonical_id
# MAGIC ),
# MAGIC pairs AS (
# MAGIC   SELECT
# MAGIC     a.skill_canonical_id AS skill_a_id,
# MAGIC     a.skill_name_en AS skill_a,
# MAGIC     b.skill_canonical_id AS skill_b_id,
# MAGIC     b.skill_name_en AS skill_b,
# MAGIC     COUNT(DISTINCT a.source_cv_id) AS co_occurrence_count
# MAGIC   FROM normalized_skills a
# MAGIC   JOIN normalized_skills b
# MAGIC     ON a.source_cv_id = b.source_cv_id
# MAGIC     AND a.skill_canonical_id < b.skill_canonical_id
# MAGIC   GROUP BY a.skill_canonical_id, a.skill_name_en, b.skill_canonical_id, b.skill_name_en
# MAGIC   HAVING COUNT(DISTINCT a.source_cv_id) >= 3
# MAGIC )
# MAGIC SELECT
# MAGIC   p.skill_a_id,
# MAGIC   p.skill_a,
# MAGIC   p.skill_b_id,
# MAGIC   p.skill_b,
# MAGIC   p.co_occurrence_count,
# MAGIC   p.co_occurrence_count * 1.0 / (ca.cv_count + cb.cv_count - p.co_occurrence_count) AS jaccard_similarity
# MAGIC FROM pairs p
# MAGIC JOIN skill_counts ca ON p.skill_a_id = ca.skill_canonical_id
# MAGIC JOIN skill_counts cb ON p.skill_b_id = cb.skill_canonical_id
# MAGIC ORDER BY co_occurrence_count DESC;

# COMMAND ----------

# DBTITLE 1,Step 4 - Autocomplete Index
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- AUTOCOMPLETADO INTELIGENTE: Vista para sugerencias en la App
# MAGIC -- ============================================================
# MAGIC -- Combina nombres canónicos + sinónimos en un índice plano
# MAGIC -- para autocomplete en la Databricks App y Genie.
# MAGIC
# MAGIC CREATE OR REPLACE VIEW skills_demo.skills_empleados.v_skill_autocomplete AS
# MAGIC
# MAGIC SELECT
# MAGIC   t.skill_canonical_id,
# MAGIC   t.skill_name_en AS display_name,
# MAGIC   'canonical' AS entry_type,
# MAGIC   t.category_l1,
# MAGIC   t.category_l2,
# MAGIC   t.is_emerging,
# MAGIC   t.frequency_in_org,
# MAGIC   'en' AS language
# MAGIC FROM skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC
# MAGIC UNION ALL
# MAGIC
# MAGIC -- Nombres en castellano
# MAGIC SELECT t.skill_canonical_id, t.skill_name_es, 'translation', t.category_l1, t.category_l2, t.is_emerging, t.frequency_in_org, 'es'
# MAGIC FROM skills_demo.skills_empleados.skill_taxonomy_silver t WHERE t.skill_name_es IS NOT NULL
# MAGIC
# MAGIC UNION ALL
# MAGIC
# MAGIC -- Nombres en alemán
# MAGIC SELECT t.skill_canonical_id, t.skill_name_de, 'translation', t.category_l1, t.category_l2, t.is_emerging, t.frequency_in_org, 'de'
# MAGIC FROM skills_demo.skills_empleados.skill_taxonomy_silver t WHERE t.skill_name_de IS NOT NULL
# MAGIC
# MAGIC UNION ALL
# MAGIC
# MAGIC -- Nombres en francés
# MAGIC SELECT t.skill_canonical_id, t.skill_name_fr, 'translation', t.category_l1, t.category_l2, t.is_emerging, t.frequency_in_org, 'fr'
# MAGIC FROM skills_demo.skills_empleados.skill_taxonomy_silver t WHERE t.skill_name_fr IS NOT NULL
# MAGIC
# MAGIC UNION ALL
# MAGIC
# MAGIC -- Sinónimos aprobados
# MAGIC SELECT
# MAGIC   syn.skill_canonical_id,
# MAGIC   syn.synonym_text AS display_name,
# MAGIC   syn.synonym_type AS entry_type,
# MAGIC   t.category_l1,
# MAGIC   t.category_l2,
# MAGIC   t.is_emerging,
# MAGIC   t.frequency_in_org,
# MAGIC   syn.synonym_language AS language
# MAGIC FROM skills_demo.skills_empleados.skill_synonyms_silver syn
# MAGIC JOIN skills_demo.skills_empleados.skill_taxonomy_silver t ON syn.skill_canonical_id = t.skill_canonical_id
# MAGIC WHERE syn.is_approved = TRUE;

# COMMAND ----------

# DBTITLE 1,Step 4 - Update Frequencies
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- ACTUALIZAR FRECUENCIAS en la taxonomía
# MAGIC -- ============================================================
# MAGIC -- Recalcular frequency_in_org basado en normalizaciones exitosas.
# MAGIC
# MAGIC MERGE INTO skills_demo.skills_empleados.skill_taxonomy_silver AS target
# MAGIC USING (
# MAGIC   SELECT skill_canonical_id, COUNT(DISTINCT source_cv_id) AS freq
# MAGIC   FROM skills_demo.skills_empleados.gold_skill_normalization
# MAGIC   WHERE skill_canonical_id IS NOT NULL
# MAGIC   GROUP BY skill_canonical_id
# MAGIC ) AS source
# MAGIC ON target.skill_canonical_id = source.skill_canonical_id
# MAGIC WHEN MATCHED THEN UPDATE SET
# MAGIC   target.frequency_in_org = source.freq,
# MAGIC   target.updated_at = current_timestamp();

# COMMAND ----------

# DBTITLE 1,Quarterly Refresh Header
# MAGIC %md
# MAGIC ## Paso 5: Actualización Trimestral del Catálogo
# MAGIC
# MAGIC Estrategia para mantener la taxonomía viva.

# COMMAND ----------

# DBTITLE 1,Step 5 - Quarterly Refresh Views
# MAGIC %sql
# MAGIC -- ============================================================
# MAGIC -- PREPARACIÓN PARA ACTUALIZACIÓN TRIMESTRAL
# MAGIC -- ============================================================
# MAGIC -- Este bloque identifica skills candidatas a incorporar al catálogo.
# MAGIC -- Se ejecuta trimestralmente como parte del proceso de gobernanza.
# MAGIC
# MAGIC -- 1. Skills nuevas propuestas (alta frecuencia, no en catálogo)
# MAGIC CREATE OR REPLACE VIEW skills_demo.skills_empleados.v_quarterly_new_skill_proposals AS
# MAGIC SELECT
# MAGIC   original_text,
# MAGIC   original_language,
# MAGIC   COUNT(*) AS occurrence_count,
# MAGIC   COUNT(DISTINCT source_cv_id) AS unique_cvs,
# MAGIC   COLLECT_SET(original_language) AS languages_seen,
# MAGIC   MIN(normalized_at) AS first_seen,
# MAGIC   MAX(normalized_at) AS last_seen
# MAGIC FROM skills_demo.skills_empleados.gold_skill_normalization
# MAGIC WHERE is_new_skill = TRUE
# MAGIC GROUP BY original_text, original_language
# MAGIC HAVING COUNT(*) >= 2  -- Al menos 2 apariciones
# MAGIC ORDER BY occurrence_count DESC;
# MAGIC
# MAGIC -- 2. Sinónimos detectados por IA (low confidence matches) para revisar
# MAGIC CREATE OR REPLACE VIEW skills_demo.skills_empleados.v_quarterly_synonym_review AS
# MAGIC SELECT
# MAGIC   original_text,
# MAGIC   skill_name_en AS mapped_to,
# MAGIC   normalization_method,
# MAGIC   similarity_score,
# MAGIC   COUNT(*) AS occurrences
# MAGIC FROM skills_demo.skills_empleados.gold_skill_normalization
# MAGIC WHERE requires_review = TRUE
# MAGIC   AND skill_canonical_id IS NOT NULL
# MAGIC GROUP BY original_text, skill_name_en, normalization_method, similarity_score
# MAGIC ORDER BY occurrences DESC;
# MAGIC
# MAGIC -- 3. Skills emergentes: alta frecuencia reciente vs histórico
# MAGIC CREATE OR REPLACE VIEW skills_demo.skills_empleados.v_quarterly_emerging_trends AS
# MAGIC SELECT
# MAGIC   t.skill_canonical_id,
# MAGIC   t.skill_name_en,
# MAGIC   t.category_l1,
# MAGIC   t.category_l2,
# MAGIC   t.frequency_in_org,
# MAGIC   t.is_emerging,
# MAGIC   -- Ratio of recent normalizations (last 90 days) vs all time
# MAGIC   SUM(CASE WHEN g.normalized_at >= DATEADD(DAY, -90, current_timestamp()) THEN 1 ELSE 0 END) AS recent_90d,
# MAGIC   COUNT(*) AS total_normalizations,
# MAGIC   ROUND(
# MAGIC     SUM(CASE WHEN g.normalized_at >= DATEADD(DAY, -90, current_timestamp()) THEN 1 ELSE 0 END) * 1.0 / NULLIF(COUNT(*), 0), 2
# MAGIC   ) AS recency_ratio
# MAGIC FROM skills_demo.skills_empleados.skill_taxonomy_silver t
# MAGIC JOIN skills_demo.skills_empleados.gold_skill_normalization g
# MAGIC   ON t.skill_canonical_id = g.skill_canonical_id
# MAGIC GROUP BY t.skill_canonical_id, t.skill_name_en, t.category_l1, t.category_l2, t.frequency_in_org, t.is_emerging
# MAGIC ORDER BY frequency_in_org DESC;
# MAGIC
# MAGIC SELECT 'Quarterly views created' AS status;

# COMMAND ----------

# DBTITLE 1,Step 5B - Quarterly Refresh Function
# ============================================================
# PASO 5B: Función de actualización trimestral automatizada
# ============================================================
# Este script se ejecutaría como tarea de Lakeflow Jobs cada trimestre.

def quarterly_taxonomy_refresh():
    """
    Flujo trimestral de actualización de la taxonomía.
    
    Pasos:
    1. Revisar propuestas de skills nuevas (v_quarterly_new_skill_proposals)
    2. Aprobar/rechazar sinónimos detectados por IA (v_quarterly_synonym_review)
    3. Actualizar flags is_emerging basado en tendencias
    4. Re-normalizar skills con baja confianza
    5. Generar informe para el comité de gobernanza
    """
    from pyspark.sql import functions as F
    
    # 1. Identificar nuevas skills con alta frecuencia
    new_proposals = spark.sql("""
        SELECT * FROM skills_demo.skills_empleados.v_quarterly_new_skill_proposals
        WHERE occurrence_count >= 3
    """)
    
    # 2. Auto-aprobar sinónimos con score >= 0.90
    auto_approve_count = spark.sql("""
        SELECT COUNT(*) FROM skills_demo.skills_empleados.v_quarterly_synonym_review
        WHERE similarity_score >= 0.90 AND occurrences >= 3
    """).collect()[0][0]
    
    # 3. Marcar emerging skills: >20% growth en 90 días
    emerging_update = spark.sql("""
        SELECT skill_canonical_id, recency_ratio
        FROM skills_demo.skills_empleados.v_quarterly_emerging_trends
        WHERE recency_ratio > 0.7  -- 70%+ de sus menciones son recientes
          AND NOT is_emerging
    """)
    
    # 4. Re-run normalización para skills con score < 0.75
    re_normalize_candidates = spark.sql("""
        SELECT COUNT(*) FROM skills_demo.skills_empleados.gold_skill_normalization
        WHERE similarity_score < 0.75 AND normalization_method = 'embedding_similarity'
    """).collect()[0][0]
    
    # Informe resumen
    report = {
        "new_skill_proposals": new_proposals.count(),
        "synonyms_auto_approvable": auto_approve_count,
        "new_emerging_candidates": emerging_update.count(),
        "re_normalize_candidates": re_normalize_candidates,
        "quarter": "Q2-2026"
    }
    
    print("=" * 60)
    print("INFORME TRIMESTRAL DE TAXONOMÍA - Q2 2026")
    print("=" * 60)
    for k, v in report.items():
        print(f"  {k}: {v}")
    print("=" * 60)
    
    return report

# Ejecutar
quarterly_taxonomy_refresh()

# COMMAND ----------

# DBTITLE 1,Recommendations for Genie & App
# MAGIC %md
# MAGIC ## Paso 6: Recomendaciones de Exposición
# MAGIC
# MAGIC ### Genie Space
# MAGIC
# MAGIC | Vista/Tabla | Caso de Uso en Genie |
# MAGIC |---|---|
# MAGIC | `skill_taxonomy_silver` | "Muestra todas las skills de la categoría Data & AI" |
# MAGIC | `skill_synonyms_silver` | "¿Cuántos sinónimos tiene Python?" |
# MAGIC | `gold_skill_normalization` | "¿Qué skills nuevas se han detectado?" |
# MAGIC | `v_skill_adjacency` | "¿Qué skills suelen acompañar a Kubernetes?" |
# MAGIC | `v_skill_autocomplete` | Búsqueda rápida para la app |
# MAGIC | `v_quarterly_new_skill_proposals` | "Lista skills pendientes de aprobación" |
# MAGIC
# MAGIC **Instrucciones para Genie**:
# MAGIC - `skill_name_en` es el nombre canónico, siempre en inglés
# MAGIC - `category_l1` tiene 4 valores: Technology, Business, Leadership, Domain
# MAGIC - `is_emerging = TRUE` indica skills con crecimiento acelerado
# MAGIC - `normalization_method` indica cómo se resolvió cada skill
# MAGIC - Usar `v_skill_autocomplete` para sugerir skills al usuario
# MAGIC
# MAGIC ### Databricks App
# MAGIC
# MAGIC **Endpoint API** (desde la App Streamlit):
# MAGIC ```python
# MAGIC # Autocomplete: buscar skills por prefix
# MAGIC df = spark.sql("""
# MAGIC   SELECT DISTINCT display_name, skill_canonical_id, category_l2, is_emerging
# MAGIC   FROM skills_demo.skills_empleados.v_skill_autocomplete
# MAGIC   WHERE LOWER(display_name) LIKE LOWER(CONCAT(:prefix, '%'))
# MAGIC   ORDER BY frequency_in_org DESC
# MAGIC   LIMIT 10
# MAGIC """)
# MAGIC ```
# MAGIC
# MAGIC **Funcionalidades recomendadas**:
# MAGIC 1. **Búsqueda con autocomplete** → `v_skill_autocomplete`
# MAGIC 2. **Explorador de taxonomía** (tree view) → `skill_taxonomy_silver` agrupado por L1/L2/L3
# MAGIC 3. **Aprobación de skills nuevas** → `v_quarterly_new_skill_proposals` con botón "Aprobar/Rechazar"
# MAGIC 4. **Dashboard de cobertura** → `gold_skill_normalization` (% exact vs synonym vs semantic vs unmatched)
# MAGIC 5. **Mapa de adyacencia** → `v_skill_adjacency` como grafo visual (networkx)
# MAGIC
# MAGIC ### Agent Memory
# MAGIC Almacenar en la memoria del agente:
# MAGIC - Skills aprobadas en la última revisión
# MAGIC - Preferencias del usuario (idioma preferido para nombres)
# MAGIC - Historial de búsquedas fallidas (para proponer nuevas skills)