package com.expense.expenseService.controller;

import com.expense.expenseService.dto.ExpenseDto;
import com.expense.expenseService.service.ExpenseService;
import lombok.NonNull;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;
import java.util.HashMap;
import java.util.UUID;

@RestController
@RequestMapping("/expense/v1")
public class ExpenseController
{

    private final ExpenseService expenseService;

    @Autowired
    ExpenseController(ExpenseService expenseService){
        this.expenseService = expenseService;
    }

    @GetMapping(path = "/getExpense")
    public ResponseEntity<List<ExpenseDto>> getExpense(
            @RequestHeader(value = "X-User-Id") @NonNull String userId,
            @RequestHeader(value = "X-Correlation-ID", required = false) String correlationIdHeader){
        String correlationId = (correlationIdHeader != null && !correlationIdHeader.isEmpty())
                ? correlationIdHeader : UUID.randomUUID().toString();
        try{
            List<ExpenseDto> expenseDtoList = expenseService.getExpenses(userId);
            return ResponseEntity.ok()
                    .header("X-Correlation-ID", correlationId)
                    .body(expenseDtoList);
        }catch(Exception ex){
            return ResponseEntity.status(HttpStatus.NOT_FOUND)
                    .header("X-Correlation-ID", correlationId)
                    .build();
        }
    }

    @PostMapping(path="/addExpense")
    public ResponseEntity<Boolean> addExpenses(
            @RequestHeader(value = "X-User-Id") @NonNull String userId,
            @RequestHeader(value = "X-Correlation-ID", required = false) String correlationIdHeader,
            @RequestBody ExpenseDto expenseDto){
        String correlationId = (correlationIdHeader != null && !correlationIdHeader.isEmpty())
                ? correlationIdHeader : UUID.randomUUID().toString();
        try{
            expenseDto.setUserId(userId);
            expenseDto.setCorrelationId(correlationId);
            return ResponseEntity.ok()
                    .header("X-Correlation-ID", correlationId)
                    .body(expenseService.createExpense(expenseDto));
        }catch (Exception ex){
            return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                    .header("X-Correlation-ID", correlationId)
                    .body(false);
        }
    }

    @PostMapping(path = "/addExpenseAsync")
    public ResponseEntity<Map<String, String>> addExpenseAsync(
            @RequestHeader(value = "X-User-Id") @NonNull String userId,
            @RequestHeader(value = "X-Correlation-ID", required = false) String correlationIdHeader,
            @RequestBody ExpenseDto expenseDto) {

        String correlationId = (correlationIdHeader != null && !correlationIdHeader.isEmpty())
                ? correlationIdHeader : UUID.randomUUID().toString();

        String eventId = UUID.randomUUID().toString();
        expenseDto.setEventId(eventId);
        expenseDto.setUserId(userId);
        expenseDto.setCorrelationId(correlationId);

        expenseService.sendExpenseToKafka(expenseDto);

        Map<String, String> response = new HashMap<>();
        response.put("event_id", eventId);
        response.put("correlation_id", correlationId);
        response.put("status", "ACCEPTED");
        return ResponseEntity.status(HttpStatus.ACCEPTED)
                .header("X-Correlation-ID", correlationId)
                .body(response);
    }

    @GetMapping(path = "/status/{eventId}")
    public ResponseEntity<Map<String, String>> getStatus(
            @RequestHeader(value = "X-User-Id") @NonNull String userId,
            @RequestHeader(value = "X-Correlation-ID", required = false) String correlationIdHeader,
            @PathVariable String eventId) {
        String correlationId = (correlationIdHeader != null && !correlationIdHeader.isEmpty())
                ? correlationIdHeader : UUID.randomUUID().toString();

        String status = expenseService.getEventStatus(eventId, userId);
        if ("FORBIDDEN".equals(status)) {
            Map<String, String> response = new HashMap<>();
            response.put("error", "Access denied: Event does not belong to authenticated user");
            return ResponseEntity.status(HttpStatus.FORBIDDEN)
                    .header("X-Correlation-ID", correlationId)
                    .body(response);
        }
        Map<String, String> response = new HashMap<>();
        response.put("event_id", eventId);
        response.put("status", status);
        response.put("correlation_id", correlationId);
        return ResponseEntity.ok()
                .header("X-Correlation-ID", correlationId)
                .body(response);
    }

    @GetMapping("/health")
    public ResponseEntity<Boolean> checkHealth(){
        return new ResponseEntity<>(true, HttpStatus.OK);
    }

}