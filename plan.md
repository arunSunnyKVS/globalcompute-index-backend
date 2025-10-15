# Project Modules & Timeline

## **Security & Secrets Management** *(1 day)*

- Migrate all secrets to **AWS Secrets Manager** / environment files  
- Remove API keys from environment variables  
- Implement **secret rotation** capability  

---

## **API Security** *(5 days)*

- Move APIs out to a **separate worker/service**  
- Implement **FastAPI**  
- Add **CORS configuration**  
- Add **rate limiting**  
- Add **API Key middleware-based authentication** for all historical APIs  
- **Remove WebSocket servers**

---

## **Scheduler Module** *(4 days)*

- Generate **price fetch jobs** for each provider + GPU combo  
- Enqueue jobs to **AWS SQS** at configured intervals  
- Add **jitter** to prevent thundering herd  

---

## **Consumer Module** *(10 days)*

- Deploy **3–5 consumer workers** (horizontally scalable)  
- Dequeue jobs from **SQS** with long polling  
- Refactor existing code to **factory pattern**  
- Fetch provider prices and store to **Redis + Arctic**  
- Publish `"price_updated"` event to **Redis pub/sub**  
- **Auto-retry** failed jobs (3 attempts → DLQ)  

---

## **Aggregator Module** *(4 days)*

- Track which providers have **fresh data per GPU**  
- Move **weightage** to configurations  
- Subscribe to `"price_updated"` events  
- Trigger **aggregation** when all required providers are ready and store to **Redis + Arctic**  
- Skip aggregation if a **critical provider is missing**

---

## **Pusher Module** *(10 days)*

- Deploy **3 pusher instances** with distributed locking  
- **CRON job** running every 3 seconds  
- Lock holder publishes to **SEDA**  
- Enforce **HIP-3 constraints** (spacing, max delta)  
- Flag **anomalies** in price changes  
- **Halt trading** on failures (in case of stale data)

---

## **Infrastructure & Testing**

- Create **SQS queues** and **DLQ**  
- Set up **Redis pub/sub** channels  
- Conduct **integration testing**  
- Infra setup in **AWS ecosystem**

---

### **Total (Optional):** 34 days  
~7 weeks for a single developer  

---

### **Additional Notes**
- **Frontend changes not scoped** (TODO: Need FE repo access)  
- Might require **only minor changes**, since API structure should remain unchanged
- **See FACTORY_PATTERNS_ANALYSIS.md** for code examples and implementation guide  
