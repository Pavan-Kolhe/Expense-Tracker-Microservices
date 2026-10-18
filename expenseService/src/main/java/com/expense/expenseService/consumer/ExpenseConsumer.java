package com.expense.expenseService.consumer;

import com.expense.expenseService.dto.ExpenseDto;
import com.expense.expenseService.service.ExpenseService;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Service;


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
    public void listen(ExpenseDto eventData) {
        try{
            // Todo: Make it transactional, and check if duplicate event (Handle idempotency) also some locking redis
            System.out.println("ExpenseConsumer: Received event " + eventData.getEventId() + " for user: " + eventData.getUserId());
            if(expenseService.checkEventExist(eventData.getEventId())) {
                System.out.println("Duplicate event detected, skipping: " + eventData.getEventId());
                return;
            }

            boolean saved = expenseService.createExpense(eventData);
            System.out.println("ExpenseConsumer: Event " + eventData.getEventId() + " saved to DB result: " + saved);
        }catch(Exception ex){
            System.err.println("ExpenseConsumer: Exception thrown while consuming kafka event: " + ex.getMessage());
            ex.printStackTrace();
        }
    }

}
