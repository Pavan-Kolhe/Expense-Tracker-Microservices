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
    public ResponseEntity<List<ExpenseDto>> getExpense(@RequestHeader(value = "X-User-Id") @NonNull String userId){
         try{
            List<ExpenseDto> expenseDtoList = expenseService.getExpenses(userId);
            return new ResponseEntity<>(expenseDtoList, HttpStatus.OK);
         }catch(Exception ex){
             return ResponseEntity.status(HttpStatus.NOT_FOUND).build();
         }
    }

    @PostMapping(path="/addExpense")
    public ResponseEntity<Boolean> addExpenses(@RequestHeader(value = "X-User-Id") @NonNull String userId, @RequestBody ExpenseDto expenseDto){
        try{
            expenseDto.setUserId(userId);
            return new ResponseEntity<>(expenseService.createExpense(expenseDto), HttpStatus.OK);
        }catch (Exception ex){
            return new ResponseEntity<>(false, HttpStatus.BAD_REQUEST);
        }
    }


    @PostMapping(path = "/addExpenseAsync")
    public ResponseEntity<Map<String, String>> addExpenseAsync(
            @RequestHeader(value = "X-User-Id") @NonNull String userId,
            @RequestBody ExpenseDto expenseDto) {

        String eventId = UUID.randomUUID().toString();
        expenseDto.setEventId(eventId);
        expenseDto.setUserId(userId);

        expenseService.sendExpenseToKafka(expenseDto);

        Map<String, String> response = new HashMap<>();
        response.put("event_id", eventId);
        response.put("status", "ACCEPTED");
        return new ResponseEntity<>(response, HttpStatus.ACCEPTED);
    }

    @GetMapping(path = "/status/{eventId}")
    public ResponseEntity<Map<String, String>> getStatus(
            @RequestHeader(value = "X-User-Id") @NonNull String userId,
            @PathVariable String eventId) {
        String status = expenseService.getEventStatus(eventId, userId);
        if ("FORBIDDEN".equals(status)) {
            Map<String, String> response = new HashMap<>();
            response.put("error", "Access denied: Event does not belong to authenticated user");
            return ResponseEntity.status(HttpStatus.FORBIDDEN).body(response);
        }
        Map<String, String> response = new HashMap<>();
        response.put("event_id", eventId);
        response.put("status", status);
        return ResponseEntity.ok(response);
    }

    @GetMapping("/health")
    public ResponseEntity<Boolean> checkHealth(){
        return new ResponseEntity<>(true, HttpStatus.OK);
    }

}