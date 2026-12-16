from langchain_community.document_loaders import TextLoader

loader = TextLoader("sample.txt")
documents = loader.load()

print("Number of documents:", len(documents))
print("Content:")
print(documents[0].page_content)

# from langchain_community.document_loaders import PyPDFLoader

# loader = PyPDFLoader("mybook.pdf")
# pages = loader.load()
# print(pages[0].page_content)