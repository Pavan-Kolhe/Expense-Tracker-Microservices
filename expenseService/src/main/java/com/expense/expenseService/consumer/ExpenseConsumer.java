package com.expense.expenseService.consumer;

import com.expense.expenseService.dto.ExpenseDto;
import com.expense.expenseService.service.ExpenseService;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Service;


import org.springframework.messaging.handler.annotation.Header;
import org.slf4j.MDC;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

@RequiredArgsConstructor
@Service
public class ExpenseConsumer
{

    private ExpenseService expenseService;

    @Autowired
    ExpenseConsumer(ExpenseService expenseService){
        this.expenseService = expenseService;
    }

    @KafkaListener(topics = "${spring.kafka.topic-json.name}", groupId = "${spring.kafka.consumer.group-id}")
    public void listen(
            ExpenseDto eventData,
            @Header(name = "correlation_id", required = false) byte[] correlationIdHeader) {

        String correlationId = null;
        if (correlationIdHeader != null && correlationIdHeader.length > 0) {
            correlationId = new String(correlationIdHeader, StandardCharsets.UTF_8);
        } else if (eventData.getCorrelationId() != null && !eventData.getCorrelationId().isEmpty()) {
            correlationId = eventData.getCorrelationId();
        } else {
            correlationId = UUID.randomUUID().toString();
        }

        MDC.put("correlationId", correlationId);
        try {
            System.out.println("[Trace: " + correlationId + "] ExpenseConsumer: Received event " + eventData.getEventId() + " for user: " + eventData.getUserId());
            if (expenseService.checkEventExist(eventData.getEventId())) {
                System.out.println("[Trace: " + correlationId + "] Duplicate event detected, skipping: " + eventData.getEventId());
                return;
            }

            boolean saved = expenseService.createExpense(eventData);
            System.out.println("[Trace: " + correlationId + "] Event " + eventData.getEventId() + " saved to DB result: " + saved);
        } catch (Exception ex) {
            System.err.println("[Trace: " + correlationId + "] Exception thrown while consuming kafka event: " + ex.getMessage());
            ex.printStackTrace();
        } finally {
            MDC.remove("correlationId");
        }
    }

}
