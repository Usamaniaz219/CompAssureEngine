import os
import glob
import logging
from dotenv import load_dotenv
load_dotenv(override=True)

# document loader and splitters
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

# azure components import
from langchain_openai import AzureOpenAIEmbeddings
from langchain_community.vectorstores import AzureSearch

# setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("indexer")

def index_docs():
    '''
    Reads the PDFs, chunks them and upload them to the Azure AI Search
    '''
    # define paths, we look for data folder
    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_folder = os.path.join(current_dir, '..', 'data')

    # check the environment variables for Azure Search
    logger.info("="*60)
    logger.info("Environment Variables check:")
    logger.info(f"AZURE_OPENAI_ENDPOINT: {os.getenv('AZURE_OPENAI_ENDPOINT')}")
    logger.info(f"AZURE_OPENAI_API_VERSION: {os.getenv('AZURE_OPENAI_API_VERSION')}")
    logger.info(f"Embedding Deployment: {os.getenv('AZURE_OPENAI_EMBEDDING_DEPLOYMENT','text-embedding-3-small')}")
    logger.info(f"AZURE_SEARCH_ENDPOINT: {os.getenv('AZURE_SEARCH_ENDPOINT')}")
    logger.info(f"AZURE_SEARCH_INDEX_NAME: {os.getenv('AZURE_SEARCH_INDEX_NAME')}")
    logger.info("="*60)

    # validate the required environment variables
    required_vars = [
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_API_KEY",
        "AZURE_SEARCH_ENDPOINT",
        "AZURE_SEARCH_API_KEY",
        "AZURE_SEARCH_INDEX_NAME"
    ]

    missing_vars = [var for var in required_vars if not os.getenv(var)]
    if missing_vars:
        logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        logger.error("Please check your .env file and ensure all the variables are set")
        return
    
    # initialize the embedding model : turn text into vectors
    try:
        logger.info("Initializing Azure OpenAI Embeddings...")
        embeddings = AzureOpenAIEmbeddings(
            azure_deployment = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT","text-embedding-3-small"),
            azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_key = os.getenv("AZURE_OPENAI_API_KEY"),
            openai_api_version = os.getenv("AZURE_OPENAI_API_VERSION","2024-02-01"),
        )

        logger.info("Embeddings model initialized successfully.")
    except Exception as e:
        logger.error(f"Failed initializing Azure OpenAI Embeddings: {str(e)}")
        logger.error("Please check your Azure OpenAI configuration and ensures correct.")
        return
    
    # intialize the azure search
    try:
        logger.info("Initializing Azure AI Search Vector Store...")
        embeddings = AzureOpenAIEmbeddings(
            azure_search_endpoint = os.getenv("AZURE_SEARCH_ENDPOINT"),
            azure_search_key = os.getenv("AZURE_SEARCH_API_KEY"),
            index_name = index_name,
            embeddings_function = embeddings.embed_query,
        )

        logger.info(f"Vector Store initialized successfully for {index_name}.")

    except Exception as e:
        logger.error(f"Failed to initialize Azure AI Search Vector Store: {str(e)}")
        logger.error("Please check your Azure Search Endpoint,API Key, and Index Name.")
        return
    
    # Find PDF files in the data folder
    pdf_files = glob.glob(os.path.join(data_folder, "*.pdf"))
    if not pdf_files:
        logger.warning(f"No PDF files found in {data_folder}. Please add some PDF documents.")
    logger.info(f"Found {len(pdf_files)} PDFs to process: {[os.path.basename(f) for f in pdf_files]}.")

    all_splits = []

    # Process each PDF file
    for pdf_file in pdf_files:
        try:
            logger.info(f"Processing {os.path.basename(pdf_file)}...")
            loader = PyPDFLoader(pdf_file)
            raw_docs = loader.load()

            # chunking stretegy
            text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
            splits = text_splitter.split_documents(raw_docs)

            for split in splits:
                split.metadata["source"] = os.path.basename(pdf_file)
            all_splits.extend(splits)
            logger.info(f"Split into {len(splits)} chunks.")

        except Exception as e:
            logger.error(f"Error processing {os.path.basename(pdf_file)}: {str(e)}")

        # upload to Azure
        if all_splits:
            logger.info(f"Uploading {len(all_splits)} chunks to Azure AI Search Index {index_name}...")
            try:
                # Azure search accepts batches automatically via this method
                vector_store.add_documents(documents=all_splits)
                logger.info("="*60)
                logger.info("indexing completed! Knowledge base is ready for retrieval....")
                logger.info(f"Total chunks indexed: {len(all_splits)}")
                logger.info("="*60)
            except Exception as e:
                logger.error(f"Failed to upload documents to Azure AI Search: {str(e)}")
                logger.error("Please check your Azure Search configuration and ensure the index is set up correctly.")
        else:
            logger.warning("No document chunks to upload to Azure AI Search.")
if __name__ == "__main__":
    index_docs()                                                                                                                                              

    

    
 