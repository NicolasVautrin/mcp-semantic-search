# Architecture de mcp-semantic-search

## Vue d'Ensemble

`mcp-semantic-search` est un serveur MCP qui permet d'indexer et de rechercher sémantiquement dans une codebase Java (Axelor) en utilisant des embeddings spécialisés et une approche RAG.

```
┌──────────────────────────────────────────────────────────────┐
│                         SOURCES                               │
└──────────────────────────────────────────────────────────────┘

┌─────────────────┐     ┌─────────────────┐
│  SQLite DB      │     │  Code Source    │
│  .callgraph.db  │     │  src/main/java  │
│                 │     │                 │
│ - symbol_index  │     │ - Classes       │
│ - edges         │     │ - Méthodes      │
│ - nodes         │     │ - Entités       │
└────────┬────────┘     └────────┬────────┘
         │                       │
         └───────────┬───────────┘
                     ▼
┌──────────────────────────────────────────────────────────────┐
│                      INDEXATION                               │
└──────────────────────────────────────────────────────────────┘

         ┌──────────────────┐
         │  Indexer Module  │
         └────────┬─────────┘
                  │
     ┌────────────┼────────────┐
     ▼            ▼            ▼
┌─────────┐  ┌─────────┐  ┌─────────┐
│ Extract │  │ Generate│  │Priority │
│ Symbols │  │   Doc   │  │ Calc    │
└────┬────┘  └────┬────┘  └────┬────┘
     │            │            │
     └────────────┼────────────┘
                  ▼
         ┌────────────────┐
         │   Chunking     │
         │  Specialized   │
         └────────┬───────┘
                  │
     ┌────────────┼────────────┬────────────┐
     ▼            ▼            ▼            ▼
  Summary    Business      Technical    Source
   Chunk      Logic         Impl         Code
             Chunk          Chunk        Chunk
     │            │            │            │
     └────────────┼────────────┴────────────┘
                  ▼
         ┌────────────────┐
         │   Embeddings   │
         └────────┬───────┘
                  │
     ┌────────────┼────────────┐
     ▼            ▼            ▼
  Doc Model    Code Model   Graph Model
  (mpnet)     (GraphCodeBERT) (custom)
     │            │            │
     └────────────┼────────────┘
                  ▼
┌──────────────────────────────────────────────────────────────┐
│                       STOCKAGE                                │
└──────────────────────────────────────────────────────────────┘

     ┌────────────┼────────────┬────────────┐
     ▼            ▼            ▼            ▼
┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
│ChromaDB  │ │ChromaDB  │ │ChromaDB  │ │ SQLite   │
│   Doc    │ │  Code    │ │Relations │ │Metadata  │
│          │ │          │ │          │ │          │
│~15K      │ │~12K      │ │~6K       │ │~33K      │
│chunks    │ │chunks    │ │chunks    │ │symbols   │
└────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘
     │            │            │            │
     └────────────┼────────────┴────────────┘
                  ▼
┌──────────────────────────────────────────────────────────────┐
│                      RECHERCHE                                │
└──────────────────────────────────────────────────────────────┘

         ┌──────────────────┐
         │  Search Engine   │
         └────────┬─────────┘
                  │
     ┌────────────┼────────────┬────────────┐
     ▼            ▼            ▼            ▼
  Intent     Semantic    Impact      Code
 Detection    Search     Analysis   Similarity
     │            │            │            │
     └────────────┼────────────┴────────────┘
                  ▼
         ┌────────────────┐
         │    Results     │
         │   + Context    │
         └────────┬───────┘
                  │
                  ▼
┌──────────────────────────────────────────────────────────────┐
│                      MCP SERVER                               │
└──────────────────────────────────────────────────────────────┘

         ┌──────────────────┐
         │   MCP Protocol   │
         └────────┬─────────┘
                  │
     ┌────────────┼────────────┬────────────┐
     ▼            ▼            ▼            ▼
  search_      search_    get_symbol   find_
   code          doc                   similar
     │            │            │            │
     └────────────┼────────────┴────────────┘
                  │
                  ▼
         ┌────────────────┐
         │  Claude Code   │
         └────────────────┘
```

## Composants Détaillés

### 1. Module d'Indexation

#### 1.1 Symbol Extractor

**Responsabilité** : Extraire les symbols depuis SQLite

```python
class SymbolExtractor:
    """Extrait les symbols depuis .callgraph.db"""

    def __init__(self, db_path: str):
        self.db = sqlite3.connect(db_path)

    def get_custom_symbols(self, modules: list[str]) -> list[Symbol]:
        """Récupère les symbols des modules custom"""
        return self.db.execute("""
            SELECT si.symbol_id, si.fqn, si.uri, si.package, n.type, n.line
            FROM symbol_index si
            JOIN nodes n ON si.symbol_id = n.symbol
            WHERE si.package IN (?)
              AND si.uri LIKE '%src/main/java%'
        """, (modules,)).fetchall()

    def get_relationships(self, symbol_id: int) -> dict:
        """Récupère call graph pour un symbol"""
        callers = self.get_callers(symbol_id)
        callees = self.get_callees(symbol_id)
        return {"callers": callers, "callees": callees}
```

#### 1.2 Documentation Generator

**Responsabilité** : Générer documentation enrichie

```python
class DocumentationGenerator:
    """Génère documentation pour les symbols"""

    def __init__(self, strategy: str = "hybrid"):
        self.strategy = strategy  # "claude", "template", "hybrid"

    def generate(self, symbol: Symbol, context: dict) -> dict:
        """Génère documentation complète"""

        if self.strategy == "claude" and symbol.criticality > 80:
            return self.generate_with_claude(symbol, context)
        else:
            return self.generate_template(symbol, context)

    def generate_with_claude(self, symbol: Symbol, context: dict) -> dict:
        """Documentation via Claude API"""
        prompt = self.build_prompt(symbol, context)
        response = anthropic_client.messages.create(
            model="claude-sonnet-4",
            messages=[{"role": "user", "content": prompt}]
        )
        return json.loads(response.content[0].text)

    def generate_template(self, symbol: Symbol, context: dict) -> dict:
        """Documentation template-based"""
        return {
            "summary": f"{symbol.type} {symbol.name} in {symbol.class_name}",
            "purpose": self.infer_purpose(symbol),
            "relationships": context["relationships"],
            "parameters": self.extract_parameters(symbol.source_code),
            "returns": self.extract_return_type(symbol.source_code)
        }
```

#### 1.3 Priority Calculator

**Responsabilité** : Calculer la criticité des symbols

```python
class PriorityCalculator:
    """Calcule score de criticité"""

    def calculate(self, symbol: Symbol, context: dict) -> float:
        score = 0

        # Entry point
        if self.is_entry_point(symbol):
            score += 100

        # Popularité (nombre d'appelants)
        score += len(context["callers"]) * 5

        # Complexité
        score += self.cyclomatic_complexity(symbol.source_code) * 2

        # Module custom
        if symbol.package in ["open-auction-base", "vpauto"]:
            score += 50

        # Visibilité
        if "public" in symbol.source_code:
            score += 30

        # Modifications récentes (git)
        score += self.git_recent_changes(symbol.file_path) * 3

        return score
```

#### 1.4 Chunker

**Responsabilité** : Découper en chunks spécialisés

```python
class Chunker:
    """Découpe symbols en chunks spécialisés"""

    def chunk(self, symbol: Symbol, documentation: dict, context: dict) -> list[Chunk]:
        chunks = []

        # Summary chunk
        chunks.append(Chunk(
            id=f"symbol_{symbol.id}_summary",
            type="summary",
            content=documentation["summary"],
            metadata={"symbol_id": symbol.id, "chunk_type": "summary"}
        ))

        # Business logic chunk
        if "business_logic" in documentation:
            chunks.append(Chunk(
                id=f"symbol_{symbol.id}_business",
                type="business_logic",
                content=documentation["business_logic"],
                metadata={"symbol_id": symbol.id, "chunk_type": "business_logic"}
            ))

        # Source code chunks (1 par méthode)
        for method_name, code in self.extract_methods(symbol.source_code).items():
            chunks.append(Chunk(
                id=f"symbol_{symbol.id}_code_{method_name}",
                type="source_code",
                content=code,
                metadata={
                    "symbol_id": symbol.id,
                    "chunk_type": "source_code",
                    "method": method_name
                }
            ))

        # Relationships chunk
        chunks.append(Chunk(
            id=f"symbol_{symbol.id}_relationships",
            type="relationships",
            content=self.format_relationships(context["relationships"]),
            metadata={"symbol_id": symbol.id, "chunk_type": "relationships"}
        ))

        return chunks
```

### 2. Module d'Embeddings

#### 2.1 Code Embedder

```python
class CodeEmbedder:
    """Embeddings spécialisés pour code"""

    def __init__(self, model_name: str = "microsoft/graphcodebert-base"):
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModel.from_pretrained(model_name)

    def embed(self, code: str) -> list[float]:
        inputs = self.tokenizer(code, return_tensors="pt",
                               truncation=True, max_length=512)
        with torch.no_grad():
            outputs = self.model(**inputs)
        embedding = outputs.last_hidden_state.mean(dim=1).squeeze()
        return embedding.tolist()

    def embed_batch(self, codes: list[str]) -> list[list[float]]:
        """Optimisé pour batch"""
        inputs = self.tokenizer(codes, return_tensors="pt",
                               truncation=True, max_length=512,
                               padding=True)
        with torch.no_grad():
            outputs = self.model(**inputs)
        embeddings = outputs.last_hidden_state.mean(dim=1)
        return embeddings.tolist()
```

#### 2.2 Documentation Embedder

```python
class DocEmbedder:
    """Embeddings pour texte/documentation"""

    def __init__(self, model_name: str = "all-mpnet-base-v2"):
        self.model = SentenceTransformer(model_name)

    def embed(self, text: str) -> list[float]:
        return self.model.encode(text).tolist()

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return self.model.encode(texts, show_progress_bar=True).tolist()
```

### 3. Module de Recherche

#### 3.1 Semantic Search Engine

```python
class SemanticSearchEngine:
    """Moteur de recherche sémantique"""

    def __init__(self):
        self.code_embedder = CodeEmbedder()
        self.doc_embedder = DocEmbedder()
        self.collection_code = get_collection("code_chunks")
        self.collection_doc = get_collection("documentation_chunks")

    def search(self, query: str, intent: str = "auto", n_results: int = 10):
        """Recherche intelligente"""

        if intent == "auto":
            intent = self.detect_intent(query)

        if intent == "code_search":
            embedding = self.code_embedder.embed(query)
            results = self.collection_code.query(
                query_embeddings=[embedding],
                n_results=n_results
            )
        elif intent == "concept":
            embedding = self.doc_embedder.embed(query)
            results = self.collection_doc.query(
                query_embeddings=[embedding],
                n_results=n_results
            )
        elif intent == "hybrid":
            results = self.hybrid_search(query, n_results)

        return self.postprocess_results(results)

    def hybrid_search(self, query: str, n_results: int):
        """Recherche dans code ET doc"""
        code_embedding = self.code_embedder.embed(query)
        doc_embedding = self.doc_embedder.embed(query)

        code_results = self.collection_code.query(
            query_embeddings=[code_embedding],
            n_results=n_results // 2
        )
        doc_results = self.collection_doc.query(
            query_embeddings=[doc_embedding],
            n_results=n_results // 2
        )

        return self.merge_and_rerank(code_results, doc_results)
```

#### 3.2 Impact Analyzer

```python
class ImpactAnalyzer:
    """Analyse d'impact via call graph"""

    def __init__(self, db_path: str):
        self.db = sqlite3.connect(db_path)

    def analyze_impact(self, symbol_id: int, depth: int = 3) -> dict:
        """Analyse impact récursif"""

        impacted = set()
        self._analyze_recursive(symbol_id, depth, impacted)

        return {
            "symbol_id": symbol_id,
            "direct_callers": self.get_callers(symbol_id),
            "indirect_callers": list(impacted),
            "depth": depth,
            "total_impacted": len(impacted)
        }

    def _analyze_recursive(self, symbol_id: int, depth: int, impacted: set):
        if depth == 0:
            return

        callers = self.get_callers(symbol_id)
        for caller in callers:
            if caller['symbol_id'] not in impacted:
                impacted.add(caller['symbol_id'])
                self._analyze_recursive(caller['symbol_id'], depth - 1, impacted)
```

### 4. MCP Server

#### 4.1 Server Core

```python
from mcp.server import Server
from mcp.types import Tool, TextContent

class SemanticSearchMCPServer:
    """Serveur MCP principal"""

    def __init__(self):
        self.server = Server("mcp-semantic-search")
        self.search_engine = SemanticSearchEngine()
        self.impact_analyzer = ImpactAnalyzer(".callgraph.db")
        self.register_tools()

    def register_tools(self):
        """Enregistre les tools MCP"""

        @self.server.list_tools()
        async def list_tools():
            return [
                Tool(
                    name="semantic_search__search_code",
                    description="Search for code using natural language or code snippets",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {"type": "string"},
                            "n_results": {"type": "integer", "default": 10},
                            "filters": {"type": "object"}
                        },
                        "required": ["query"]
                    }
                ),
                # ... autres tools
            ]

        @self.server.call_tool()
        async def call_tool(name: str, arguments: dict):
            if name == "semantic_search__search_code":
                results = self.search_engine.search(
                    query=arguments["query"],
                    intent="code_search",
                    n_results=arguments.get("n_results", 10)
                )
                return [TextContent(type="text", text=json.dumps(results, indent=2))]

            elif name == "semantic_search__analyze_impact":
                impact = self.impact_analyzer.analyze_impact(
                    symbol_id=arguments["symbol_id"],
                    depth=arguments.get("depth", 3)
                )
                return [TextContent(type="text", text=json.dumps(impact, indent=2))]

            # ... autres tools

    def run(self):
        """Lance le serveur"""
        import asyncio
        asyncio.run(self.server.run())
```

## Flux de Données

### Indexation

```
1. SymbolExtractor.get_custom_symbols()
   → Liste de 10,000 symbols

2. PriorityCalculator.calculate()
   → Tri par criticité

3. Pour chaque symbol:
   a. DocumentationGenerator.generate()
      → Documentation enrichie
   b. Chunker.chunk()
      → 6 chunks par symbol
   c. CodeEmbedder.embed() + DocEmbedder.embed()
      → Vecteurs 768-dim
   d. ChromaDB.add()
      → Stockage

4. Résultat:
   - 15K doc chunks dans collection_doc
   - 12K code chunks dans collection_code
   - 6K relation chunks dans collection_relations
```

### Recherche

```
1. User query: "Comment annuler une facture ?"

2. SemanticSearchEngine.detect_intent()
   → intent = "concept"

3. DocEmbedder.embed(query)
   → Vecteur [0.2, 0.8, ..., 0.5]

4. collection_doc.query(embedding)
   → Top 10 chunks similaires

5. Postprocess:
   - Récupération contexte complet
   - Formatting
   - Ajout métadonnées

6. Retour MCP:
   → JSON structuré à Claude Code
```

## Performance

### Indexation

- **10K symbols** : ~4 heures
  - Extraction : 1 min
  - Documentation (Claude) : 2h
  - Chunking : 10 min
  - Embeddings : 30 min
  - Stockage : 5 min

### Recherche

- **Latence moyenne** : 50-100ms
  - Embedding query : 10ms
  - ChromaDB search : 30-80ms
  - Postprocess : 10ms

### Espace

- **Modèles** : 1 GB (une fois)
- **Index ChromaDB** : 250 MB
- **SQLite** : Existante

**Total** : ~1.25 GB

## Conclusion

Architecture modulaire, scalable et performante pour recherche sémantique dans le code avec RAG et embeddings spécialisés.
