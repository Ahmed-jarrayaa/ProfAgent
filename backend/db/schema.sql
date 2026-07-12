-- ============================================================
-- Schéma PostgreSQL - Assistant Algèbre & Analyse (Bac Tunisie)
-- Nécessite l'extension pgvector
-- ============================================================

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto; -- pour gen_random_uuid()

-- ------------------------------------------------------------
-- 1. Utilisateurs
-- ------------------------------------------------------------
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(255) UNIQUE NOT NULL,
    password_hash   VARCHAR(255) NOT NULL,
    full_name       VARCHAR(255),
    role            VARCHAR(20) NOT NULL DEFAULT 'student', -- 'student' | 'teacher' | 'admin' (futur)
    school_level    VARCHAR(50), -- ex: '7eme', '8eme', '9eme', '1ere_secondaire', '2eme_secondaire', 'bac'
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------
-- 2. Structure du programme scolaire
-- ------------------------------------------------------------
CREATE TABLE levels (
    id      SERIAL PRIMARY KEY,
    code    VARCHAR(50) UNIQUE NOT NULL,   -- ex: '7eme', 'bac_maths', 'bac_sciences'
    name    VARCHAR(255) NOT NULL,         -- ex: '7ème année de base'
    order_index INT NOT NULL DEFAULT 0
);

CREATE TABLE subjects (
    id      SERIAL PRIMARY KEY,
    code    VARCHAR(50) UNIQUE NOT NULL,   -- ex: 'algebre', 'analyse'
    name    VARCHAR(255) NOT NULL
);

CREATE TABLE chapters (
    id          SERIAL PRIMARY KEY,
    level_id    INT NOT NULL REFERENCES levels(id) ON DELETE CASCADE,
    subject_id  INT NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    title       VARCHAR(255) NOT NULL,      -- ex: 'Équations du second degré'
    order_index INT NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------
-- 3. Documents PDF importés
-- ------------------------------------------------------------
CREATE TABLE documents (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chapter_id      INT NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
    title           VARCHAR(255) NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    storage_path    TEXT NOT NULL,          -- chemin vers le fichier stocké
    uploaded_by     UUID REFERENCES users(id),
    page_count      INT,
    status          VARCHAR(20) NOT NULL DEFAULT 'pending', -- 'pending' | 'processing' | 'indexed' | 'error'
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ------------------------------------------------------------
-- 4. Chunks + embeddings (RAG)
-- ------------------------------------------------------------
CREATE TABLE document_chunks (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id     UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index     INT NOT NULL,           -- ordre du chunk dans le document
    content         TEXT NOT NULL,          -- texte brut (formules en LaTeX si possible)
    page_number     INT,
    embedding       vector(1024),           -- dimension à ajuster selon le modèle Voyage utilisé (ex: voyage-4 = 1024)
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Index pour recherche de similarité vectorielle (HNSW recommandé pour pgvector récent)
CREATE INDEX idx_document_chunks_embedding
    ON document_chunks USING hnsw (embedding vector_cosine_ops);

CREATE INDEX idx_document_chunks_document_id ON document_chunks(document_id);

-- ------------------------------------------------------------
-- 5. Conversations et messages (historique du chat)
-- ------------------------------------------------------------
CREATE TABLE conversations (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title       VARCHAR(255),               -- généré automatiquement à partir du 1er message
    chapter_id  INT REFERENCES chapters(id), -- contexte optionnel (chapitre ciblé)
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE messages (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role            VARCHAR(20) NOT NULL,   -- 'user' | 'assistant'
    content         TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Traçabilité : quels chunks ont servi à générer une réponse (citations)
CREATE TABLE message_citations (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id  UUID NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
    chunk_id    UUID NOT NULL REFERENCES document_chunks(id) ON DELETE CASCADE,
    relevance_score FLOAT
);

-- ------------------------------------------------------------
-- 6. Exercices générés (bibliothèque partagée par chapitre)
-- ------------------------------------------------------------
CREATE TABLE exercises (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chapter_id      INT NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
    conversation_id UUID REFERENCES conversations(id), -- si généré à la demande depuis un chat (futur)
    difficulty      VARCHAR(20) NOT NULL DEFAULT 'moyen',  -- 'facile' | 'moyen' | 'difficile'
    statement       TEXT NOT NULL,           -- énoncé de l'exercice
    correction      TEXT NOT NULL,           -- corrigé détaillé
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Traçabilité : sur quels chunks l'exercice a été basé
CREATE TABLE exercise_sources (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    exercise_id UUID NOT NULL REFERENCES exercises(id) ON DELETE CASCADE,
    chunk_id    UUID NOT NULL REFERENCES document_chunks(id) ON DELETE CASCADE
);

-- Suivi de la progression d'un élève sur les exercices (historique)
CREATE TABLE student_exercise_attempts (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    exercise_id     UUID NOT NULL REFERENCES exercises(id) ON DELETE CASCADE,
    marked_done     BOOLEAN NOT NULL DEFAULT false,
    viewed_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (user_id, exercise_id)
);

-- ------------------------------------------------------------
-- Index utiles
-- ------------------------------------------------------------
CREATE INDEX idx_conversations_user_id ON conversations(user_id);
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_exercises_chapter_id ON exercises(chapter_id);
CREATE INDEX idx_student_exercise_attempts_user_id ON student_exercise_attempts(user_id);
CREATE INDEX idx_documents_chapter_id ON documents(chapter_id);