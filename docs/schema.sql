-- Target schema for design validation only. Apply after backend/init.sql to an empty database.
CREATE TABLE users (
  id uuid PRIMARY KEY, email text UNIQUE NOT NULL,
  password_hash text NOT NULL, display_name text NOT NULL, locale text NOT NULL DEFAULT 'vi'
);
CREATE TABLE videos (
  id text PRIMARY KEY, owner_id uuid NOT NULL REFERENCES users,
  name text NOT NULL, size_bytes bigint NOT NULL CHECK(size_bytes > 0),
  width integer NOT NULL, height integer NOT NULL, fps float NOT NULL CHECK(fps > 0),
  duration_s float NOT NULL CHECK(duration_s > 0), codec text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(), status text NOT NULL
);
CREATE INDEX history ON videos(owner_id,created_at DESC);
CREATE TABLE calibrations (
  video_id text PRIMARY KEY REFERENCES videos ON DELETE CASCADE,
  corners jsonb NOT NULL CHECK(jsonb_array_length(corners)=4),
  side text NOT NULL CHECK(side IN ('near','far')), matrix jsonb NOT NULL
);
CREATE TABLE analyses (
  id uuid PRIMARY KEY, video_id text NOT NULL REFERENCES videos ON DELETE CASCADE,
  config jsonb NOT NULL, trajectory_key text NOT NULL, metrics jsonb NOT NULL,
  active_s float CHECK(active_s>0), created_at timestamptz DEFAULT now()
);
CREATE TABLE rallies (
  id uuid PRIMARY KEY, analysis_id uuid NOT NULL REFERENCES analyses ON DELETE CASCADE,
  start_s float NOT NULL CHECK(start_s>=0), end_s float NOT NULL CHECK(end_s>start_s),
  corrected boolean DEFAULT false, metrics jsonb NOT NULL
);
CREATE TABLE documents (
  id uuid PRIMARY KEY, title text NOT NULL, source_url text NOT NULL,
  checksum text UNIQUE NOT NULL, verified_at timestamptz NOT NULL
);
CREATE TABLE chunks (
  id uuid PRIMARY KEY, document_id uuid NOT NULL REFERENCES documents ON DELETE CASCADE,
  locator text NOT NULL, content text NOT NULL, embedding vector(1024) NOT NULL
);
CREATE INDEX semantic_lookup ON chunks USING hnsw(embedding vector_cosine_ops);
CREATE TABLE messages (
  id uuid PRIMARY KEY, analysis_id uuid NOT NULL REFERENCES analyses ON DELETE CASCADE,
  question text NOT NULL, answer text NOT NULL, evidence jsonb NOT NULL, created_at timestamptz DEFAULT now()
);
CREATE TABLE citations (
  message_id uuid REFERENCES messages ON DELETE CASCADE,
  chunk_id uuid REFERENCES chunks, PRIMARY KEY(message_id,chunk_id)
);
