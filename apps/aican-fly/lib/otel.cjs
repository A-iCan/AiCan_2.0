const { NodeSDK } = require('@opentelemetry/sdk-node')
const { getNodeAutoInstrumentations } = require('@opentelemetry/auto-instrumentations-node')
const { OTLPTraceExporter } = require('@opentelemetry/exporter-trace-otlp-proto')
if (!global.__OTEL_SDK__) {
  const sdk = new NodeSDK({ traceExporter: new OTLPTraceExporter({}), instrumentations: [ getNodeAutoInstrumentations() ] })
  sdk.start().then(()=>{ /* started */ })
  global.__OTEL_SDK__ = sdk
}
module.exports = {}