import storage from './storage'
import proxyWithPersist, { PersistStrategy } from './valtio-persist'

export type ChunkingStrategy = 'naive' | 'overlapping' | 'semantic' | 'deepdoc'
export type RetrievalMethod = 'vector' | 'keyword'

const state = proxyWithPersist({
  name: 'config',
  version: 1,
  getStorage: () => storage,
  persistStrategies: {
    chunkingStrategy: PersistStrategy.SingleFile,
    retrievalMethods: PersistStrategy.SingleFile,
    enableRerank: PersistStrategy.SingleFile,
    enableQueryExpansion: PersistStrategy.SingleFile,
    enableContextCompression: PersistStrategy.SingleFile,
    enableHighlight: PersistStrategy.SingleFile,
    enableAsyncParsing: PersistStrategy.SingleFile,
    enableSemanticCache: PersistStrategy.SingleFile,
    selectedKnowledgeBaseIds: PersistStrategy.SingleFile,
    llmProvider: PersistStrategy.SingleFile,
    llmModel: PersistStrategy.SingleFile,
    llmApiKey: PersistStrategy.SingleFile,
    llmBaseUrl: PersistStrategy.SingleFile,
    displayEvaluationCenter: PersistStrategy.SingleFile,
    displaySystemMonitor: PersistStrategy.SingleFile,
    enableRecommendedQuestions: PersistStrategy.SingleFile,
    enableCitation: PersistStrategy.SingleFile,
    enableWebSearch: PersistStrategy.SingleFile,
    embedProvider: PersistStrategy.SingleFile,
    embedModel: PersistStrategy.SingleFile,
    embedApiKey: PersistStrategy.SingleFile,
    embedBaseUrl: PersistStrategy.SingleFile,
    enableBoostFilename: PersistStrategy.SingleFile,
  },
  migrations: {},

  initialState: {
    chunkingStrategy: 'naive' as ChunkingStrategy,
    retrievalMethods: ['vector', 'keyword'] as RetrievalMethod[],
    enableRerank: false,
    enableQueryExpansion: false,
    enableContextCompression: false,
    enableHighlight: true,
    enableAsyncParsing: false,
    enableSemanticCache: false,
    selectedKnowledgeBaseIds: [] as string[],
    llmProvider: 'DASHSCOPE',
    llmModel: '',
    llmApiKey: '',
    llmBaseUrl: '',
    displayEvaluationCenter: true,
    displaySystemMonitor: true,
    enableRecommendedQuestions: true,
    enableCitation: true,
    enableWebSearch: false,
    embedProvider: 'DASHSCOPE',
    embedModel: '',
    embedApiKey: '',
    embedBaseUrl: '',
    enableBoostFilename: true,
  },
})

const actions = {
  setChunkingStrategy(strategy: ChunkingStrategy) {
    state.chunkingStrategy = strategy
  },
  setRetrievalMethods(methods: RetrievalMethod[]) {
    state.retrievalMethods = methods
  },
  setEnableRerank(enable: boolean) {
    state.enableRerank = enable
  },
  setEnableQueryExpansion(enable: boolean) {
    state.enableQueryExpansion = enable
  },
  setEnableContextCompression(enable: boolean) {
    state.enableContextCompression = enable
  },
  setEnableHighlight(enable: boolean) {
    state.enableHighlight = enable
  },
  setEnableAsyncParsing(enable: boolean) {
    state.enableAsyncParsing = enable
  },
  setEnableSemanticCache(enable: boolean) {
    state.enableSemanticCache = enable
  },
  setSelectedKnowledgeBaseIds(ids: string[]) {
    state.selectedKnowledgeBaseIds = ids
  },
  setLlmProvider(provider: string) {
    state.llmProvider = provider
  },
  setLlmModel(model: string) {
    state.llmModel = model
  },
  setLlmApiKey(key: string) {
    state.llmApiKey = key
  },
  setLlmBaseUrl(url: string) {
    state.llmBaseUrl = url
  },
  setDisplayEvaluationCenter(display: boolean) {
    state.displayEvaluationCenter = display
  },
  setDisplaySystemMonitor(display: boolean) {
    state.displaySystemMonitor = display
  },
  setEnableRecommendedQuestions(enable: boolean) {
    state.enableRecommendedQuestions = enable
  },
  setEnableCitation(enable: boolean) {
    state.enableCitation = enable
  },
  setEnableWebSearch(enable: boolean) {
    state.enableWebSearch = enable
  },
  setEmbedProvider(provider: string) {
    state.embedProvider = provider
  },
  setEmbedModel(model: string) {
    state.embedModel = model
  },
  setEmbedApiKey(key: string) {
    state.embedApiKey = key
  },
  setEmbedBaseUrl(url: string) {
    state.embedBaseUrl = url
  },
  setEnableBoostFilename(enable: boolean) {
    state.enableBoostFilename = enable
  },
}

export const configState = state
export const configActions = actions
