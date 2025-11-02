export function health(){ return {status:"ok"} }
if (import.meta.url === `file://${process.argv[1]}`) console.log(health());