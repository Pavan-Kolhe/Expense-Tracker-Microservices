package com.expense.expenseService.service;


import com.expense.expenseService.dto.ExpenseDto;
import com.expense.expenseService.entities.Expense;
import com.expense.expenseService.repository.ExpenseRepository;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.AllArgsConstructor;
import org.apache.logging.log4j.util.Strings;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Objects;
import java.util.Optional;

@Service
public class ExpenseService {
    private final ExpenseRepository expenseRepository;
    private final KafkaTemplate<Object, Object> kafkaTemplate;

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Value("${spring.kafka.topic-json.name}")
    private String expenseTopic;

    @Autowired
    ExpenseService(ExpenseRepository expenseRepository, KafkaTemplate<Object, Object> kafkaTemplate){
        this.expenseRepository = expenseRepository;
        this.kafkaTemplate = kafkaTemplate;

    }

    public void sendExpenseToKafka(ExpenseDto expenseDto) {
        // userId is the partition key: guarantees chronological order per user!
        org.apache.kafka.clients.producer.ProducerRecord<Object, Object> record =
                new org.apache.kafka.clients.producer.ProducerRecord<>(expenseTopic, expenseDto.getUserId(), expenseDto);
        if (expenseDto.getCorrelationId() != null) {
            record.headers().add("correlation_id", expenseDto.getCorrelationId().getBytes(java.nio.charset.StandardCharsets.UTF_8));
        }
        kafkaTemplate.send(record);
    }

    public boolean createExpense(ExpenseDto expenseDto){
        setCurrency(expenseDto);
        Expense expense = objectMapper.convertValue(expenseDto, Expense.class);
        if (expense.getEventId() == null && expenseDto.getEventId() != null) {
            expense.setEventId(expenseDto.getEventId());
        }
        if (expense.getUserId() == null && expenseDto.getUserId() != null) {
            expense.setUserId(expenseDto.getUserId());
        }
        try{
            expenseRepository.save(expense);
            return true;
        }catch(DataIntegrityViolationException ex){
            String eventId = expense.getEventId();
            if(eventId != null && !eventId.isEmpty() && expenseRepository.existsByEventId(eventId)){
                return false; // Duplicate event_id race caught idempotently; do not route to DLT
            }
            throw ex;
        }
    }
    private void setCurrency(ExpenseDto expenseDto){
        if(Objects.isNull(expenseDto.getCurrency())){
            expenseDto.setCurrency("inr");
        }
    }

    public boolean checkEventExist(String eventId){
        if(eventId == null || eventId.isEmpty()) return false;
        return expenseRepository.existsByEventId(eventId);
    }

    public String getEventStatus(String eventId, String userId) {
        if (eventId == null || eventId.isEmpty()) {
            return "NOT_FOUND";
        }
        Optional<Expense> expenseOpt = expenseRepository.findByEventId(eventId);
        if (expenseOpt.isPresent()) {
            Expense expense = expenseOpt.get();
            if (!expense.getUserId().equals(userId)) {
                return "FORBIDDEN";
            }
            return "COMPLETED";
        }
        return "PENDING";
    }
    public boolean updateExpense(ExpenseDto expenseDto){
        setCurrency(expenseDto);
        Optional<Expense> expenseFoundOpt = expenseRepository.findByUserIdAndExternalId(expenseDto.getUserId(), expenseDto.getExternalId());
        if(expenseFoundOpt.isEmpty()){
            return false;
        }
        Expense expense = expenseFoundOpt.get();
        expense.setAmount(expenseDto.getAmount());
        expense.setMerchant(Strings.isNotBlank(expenseDto.getMerchant())?expenseDto.getMerchant():expense.getMerchant());
        expense.setCurrency(Strings.isNotBlank(expenseDto.getCurrency())?expenseDto.getMerchant():expense.getCurrency());
        expenseRepository.save(expense);
        return true;
    }

    public List<ExpenseDto> getExpenses(String userId){
        List<Expense> expenseOpt = expenseRepository.findByUserId(userId);
        return objectMapper.convertValue(expenseOpt, new TypeReference<List<ExpenseDto>>() {});
    }
    



}
