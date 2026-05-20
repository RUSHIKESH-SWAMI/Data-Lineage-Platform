import os
import json
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate

class LineageParser:
    def __init__(self):
        # Initialize the LLM. We keep temperature at 0 for deterministic, analytical outputs.
        # Make sure your GOOGLE_API_KEY is set in your environment variables.
        self.llm = ChatGoogleGenerativeAI(model="gemini-1.5-pro", temperature=0)
        
        # Configure chunking for massive PySpark/SQL scripts
        # We overlap chunks slightly so we don't sever an important SQL JOIN or PySpark function in half.
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=2500,
            chunk_overlap=250,
            separators=["\n\n", "\n", ";", " "]
        )

    def process_script(self, script_content):
        """Orchestrates the chunking and extraction pipeline."""
        chunks = self.text_splitter.split_text(script_content)
        parsed_results = []
        
        for chunk in chunks:
            extracted_data = self._extract_semantics(chunk)
            if extracted_data:
                parsed_results.append(extracted_data)
                
        return self._consolidate_results(parsed_results)

    def _extract_semantics(self, chunk):
        """Uses Gemini to identify tables, columns, and explain the business logic."""
        prompt = PromptTemplate(
            input_variables=["code_chunk"],
            template="""
            You are an expert Data Engineer. Analyze the following SQL/PySpark code chunk.
            Identify the source tables, target tables, and column-level transformations.
            Provide a human-readable semantic explanation of the business logic (filters, joins, aggregations).
            
            Code Chunk:
            {code_chunk}
            
            Return ONLY a valid JSON object matching this schema:
            {{
                "source_assets": ["schema.table_a"],
                "target_assets": ["schema.table_b"],
                "transformations": [
                    {{
                        "target_column": "net_deposit",
                        "source_columns": ["amount"],
                        "semantic_explanation": "Calculated by adding 18% GST to the amount where transaction type is UPI."
                    }}
                ]
            }}
            """
        )
        
        chain = prompt | self.llm
        response = chain.invoke({"code_chunk": chunk})
        
        # Strip markdown formatting if the LLM includes it and parse to dict
        clean_json = response.content.replace('```json', '').replace('```', '').strip()
        try:
            return json.loads(clean_json)
        except json.JSONDecodeError:
            print("Failed to parse LLM output as JSON.")
            return None

    def _consolidate_results(self, results):
        """
        Stub to merge lineage from multiple chunks into a single graph.
        We will expand this to handle cross-chunk dependencies later.
        """
        return results